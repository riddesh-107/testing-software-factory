# AWS error pipeline: CloudWatch → GitHub context → Groq → Slack

```
error-generator ──logs──▶ CloudWatch Logs ──subscription filter──▶ error-extractor
                                                                     │ 1. parse traceback
                                                                     │ 2. dedup (DynamoDB)
                                                                     │ 3. GitHub: fetch only the files in the traceback
                                                                     │ 4. Groq: root cause + fix
                                                                     ▼ 5.
                                                                   Slack
```

| Resource | Purpose |
|---|---|
| `<stack>-error-generator` | Test Lambda that raises `ZeroDivisionError` |
| `/aws/lambda/<stack>-error-generator` log group | Created by the stack so the subscription filter can attach |
| `<stack>-error-extractor` | Parse → dedup → GitHub fetch → Groq → Slack (no async retries, to avoid double posts) |
| DynamoDB table | Dedup store: one short-lived record per distinct error |
| Secrets Manager secret (created by you) | `GITHUB_TOKEN`, `GROQ_API_KEY`, `SLACK_WEBHOOK_URL` |

## Prerequisites

- AWS CLI v2, configured: `aws configure` (region `ap-south-1`)
- AWS SAM CLI: `sam --version`
- A fine-grained GitHub token: **Contents: Read-only** on `riddesh-107/Auto-Migration`
- A Groq API key and a Slack incoming webhook URL

No `sam build` is needed: the functions use only the Python standard library and boto3
(already in the Lambda runtime), so `sam deploy` packages the folders directly.

## 1. Push this project to GitHub

The extractor reads the generator's source from the repo, so the code must be there,
and match what is deployed (otherwise line numbers won't line up).

- Project at the repo root → leave `RepoBasePath` empty.
- Project in a subfolder, e.g. `aws-error-pipeline/` → pass `RepoBasePath=aws-error-pipeline/`
  (trailing slash) in step 3.

`.gitignore` already excludes `secrets.json`. Never commit real keys.

## 2. Create the secret (once)

Copy `secrets.example.json` to `secrets.json`, fill in the real values, then:

```
aws secretsmanager create-secret --name error-pipeline/secrets --secret-string file://secrets.json --region ap-south-1
```

To change a value later:

```
aws secretsmanager put-secret-value --secret-id error-pipeline/secrets --secret-string file://secrets.json --region ap-south-1
```

Delete `secrets.json` locally afterwards if you like; the stack only uses the copy in AWS.

## 3. Deploy

Project at the repo root:

```
sam deploy --stack-name error-pipeline --region ap-south-1 --resolve-s3 --capabilities CAPABILITY_IAM
```

Project in a subfolder (other parameters optional, defaults shown in `template.yaml`):

```
sam deploy --stack-name error-pipeline --region ap-south-1 --resolve-s3 --capabilities CAPABILITY_IAM --parameter-overrides RepoBasePath=aws-error-pipeline/ GithubRef=main GroqModel=llama-3.3-70b-versatile DedupTtlSeconds=0
```

`DedupTtlSeconds=0` turns dedup off, which is handy while testing. The default (300) reports
the same error at most once every 5 minutes.

Redeploy with the same command after any code or template change.

## 4. Test

Trigger the error:

```
aws lambda invoke --function-name error-pipeline-error-generator --region ap-south-1 out.json
```

The command returns a `FunctionError: Unhandled` response. That is expected.
Within ~15–30 seconds a Slack message should arrive with the error, the suggested fix,
and a line such as `Code used: functions/error_generator/app.py:2`.

Watch each stage:

```
sam logs --stack-name error-pipeline --region ap-south-1 --name ErrorExtractorFunction --tail
```

## 5. Troubleshooting

| Where | Log line | Meaning / fix |
|---|---|---|
| extractor | nothing at all | Wait up to a minute (CloudWatch batches). Check the filter pattern matches. |
| extractor | `DUPLICATE ... skipped` | Same error within the dedup window. Wait, or deploy with `DedupTtlSeconds=0`. |
| extractor | `AccessDeniedException` / `ResourceNotFoundException` on secret | Secret name or region differs from `SecretName`. |
| extractor | `KeyError: 'GITHUB_TOKEN'` (or other key) | Secret JSON is missing that key or it is misspelled. |
| extractor | `Problems: ['...: GitHub 404 ...']` | Code not pushed, wrong `RepoBasePath`, or wrong `GithubRef`. |
| extractor | `Problems: ['...: GitHub 401']` | Token wrong or expired. |
| extractor | `Groq HTTP error: 401 / 404` | Wrong API key / model ID not valid on Groq. |
| extractor | `Slack response: 200 ok` but nothing visible | Check which channel the webhook posts to. |

## How deduplication works

Each error gets a signature: hash of (log group + exception type + innermost file:line).
Before doing any work, the extractor does a *conditional* write of that signature to
DynamoDB with an expiry time `now + DedupTtlSeconds`:

- No record yet (or the old one has expired) → write succeeds → error is processed.
- A live record exists → write is rejected → error is skipped (`DUPLICATE` in logs).

The conditional write is atomic, so even when several extractor instances run in
parallel during an error storm, exactly one of them wins and posts to Slack. DynamoDB's
TTL then deletes old records automatically. Set `DedupTtlSeconds=0` to turn it off;
the table then just sits unused (pay-per-request, so it costs nothing when idle).

## Monitoring more Lambdas later

1. Put the function's code under `functions/<name>/` and add it to `template.yaml`.
2. Add its log group as another `CloudWatchLogs` event on `ErrorExtractorFunction`
   (one subscription per log group).
3. Add `"/aws/lambda/<function-name>": "<RepoBasePath>functions/<name>/"` to `SOURCE_MAP`.

## Clean up

```
sam delete --stack-name error-pipeline --region ap-south-1
aws secretsmanager delete-secret --secret-id error-pipeline/secrets --force-delete-without-recovery --region ap-south-1
```

The Lambdas you created by hand earlier are separate and unaffected. Delete them (and the
subscription filter on the old `error-generator` log group) once this stack works.
