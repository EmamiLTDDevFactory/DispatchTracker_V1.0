# Deploying the API to AWS Lambda (AWS SAM)

Prereqs:
- AWS CLI configured (`aws configure`)
- AWS SAM CLI installed (`sam`)
- Docker (for `sam build --use-container`) is strongly recommended

Quick deploy steps:

1. From repo root, build the Lambda:

```bash
cd api
sam build --use-container
```

2. Deploy interactively (creates an S3 bucket for packaging and an API Gateway):

```bash
sam deploy --guided
```

Follow prompts. Important values:
- Stack Name: `emami-dis-api`
- AWS Region: choose your region
- Allow SAM to create roles (Y)

3. After deploy completes, note the output `ApiUrl` — that's your API base URL.

Environment variables / secrets:
- Do not check secrets into source. Provide required configuration via:
  - Lambda Console → Configuration → Environment variables (manual)
  - Or modify `template.yaml` to include secure references (Secrets Manager)

Local testing:
- You can run `uvicorn main:app --reload` in `api/` for local development.
- The `.env` file loader is kept for local dev, but in Lambda prefer environment variables.

Troubleshooting:
- If a dependency fails to import in Lambda, ensure `sam build --use-container` is used so native wheels are built in an Amazon Linux container.
- Check CloudWatch Logs for function logs.
