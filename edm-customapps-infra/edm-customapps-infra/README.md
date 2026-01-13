# EDMCustomApps Infrastructure

## Overview

Enterprise-grade CloudFormation infrastructure for EDMCustomApps with:
- VPC with public/private subnets, NAT Gateway
- Application Load Balancer
- ECS Fargate Cluster and Service
- S3 Buckets (artifacts, logs)
- Lambda Functions
- **Secrets Manager** (JFrog Artifactory, OIDC credentials)
- **Systems Manager Parameter Store** (DockerHub, Artifactory config)
- Security Groups

## Naming Conventions

### Resource Naming
```
hq-<Workstream>-<AppName>-<Env>-<ResourceType>-<Purpose>
Example: hq-edm-customapps-dev-alb
```

### Secrets Manager Naming
```
av-edm/cicd/<purpose>
Examples:
- av-edm/cicd/streamlit-docker-artifactory
- av-edm/cicd/streamlit-OIDC-credentials
```

### Parameter Store Naming
```
/av-edm/cicd/<purpose>
Examples:
- /av-edm/cicd/dockerhub-token
- /av-edm/cicd/dockerhub-user
- /av-edm/cicd/streamlit-docker-artifactory-user
- /av-edm/cicd/streamlit-docker-artifactory-api-key
- /av-edm/cicd/streamlit-docker-artifactory-url
```

## Repository Structure

```
edm-customapps-infra/
├── templates/
│   ├── root.yml                    # Main nested stack orchestrator
│   ├── network/
│   │   └── vpc.yml                 # VPC, Subnets, NAT, Routes
│   ├── security/
│   │   └── sg.yml                  # Security Groups
│   ├── alb/
│   │   └── alb.yml                 # Load Balancer, Target Group
│   ├── s3/
│   │   └── buckets.yml             # S3 Buckets
│   ├── lambda/
│   │   └── functions.yml           # Lambda Functions
│   ├── ecs/
│   │   └── cluster-service.yml     # ECS Cluster, Service (with Secrets)
│   └── secrets/
│       └── secrets-params.yml      # Secrets Manager & Parameter Store
├── params/
│   ├── dev.json                    # DEV parameters
│   ├── qa.json                     # QA parameters
│   ├── uat.json                    # UAT parameters
│   └── prod.json                   # PROD parameters
├── lambda_src/
│   ├── app.py                      # Lambda function code
│   └── hello.zip                   # Lambda deployment package
├── docs/
│   └── PIPELINE_SETUP_GUIDE.md     # CodePipeline setup guide
├── buildspec.yml                   # CodeBuild specification
└── README.md
```

## Secrets and Parameters Created

### AWS Secrets Manager

| Secret Name | Description | Keys |
|-------------|-------------|------|
| `av-edm/cicd/streamlit-docker-artifactory` | JFrog Artifactory credentials | username, password |
| `av-edm/cicd/streamlit-OIDC-credentials` | OIDC for Streamlit App Launcher | client_id, client_secret |

### AWS Systems Manager Parameter Store

| Parameter Name | Type | Description |
|----------------|------|-------------|
| `/av-edm/cicd/dockerhub-token` | SecureString | DockerHub access token |
| `/av-edm/cicd/dockerhub-user` | String | DockerHub username |
| `/av-edm/cicd/streamlit-docker-artifactory-user` | String | Artifactory username |
| `/av-edm/cicd/streamlit-docker-artifactory-api-key` | SecureString | Artifactory API key |
| `/av-edm/cicd/streamlit-docker-artifactory-url` | String | Artifactory URL |

## Quick Start

### Deploy via AWS CLI

```bash
# 1. Create S3 bucket for nested templates
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
aws s3 mb s3://hq-edm-customapps-pipeline-${ACCOUNT_ID}

# 2. Upload Lambda code
aws s3 cp lambda_src/hello.zip s3://hq-edm-customapps-pipeline-${ACCOUNT_ID}/lambda/hello.zip

# 3. Package the template
aws cloudformation package \
  --template-file templates/root.yml \
  --s3-bucket hq-edm-customapps-pipeline-${ACCOUNT_ID} \
  --output-template-file packaged-root.yml

# 4. Deploy to DEV
aws cloudformation deploy \
  --template-file packaged-root.yml \
  --stack-name hq-edm-customapps-dev \
  --parameter-overrides file://params/dev.json \
  --capabilities CAPABILITY_IAM CAPABILITY_NAMED_IAM CAPABILITY_AUTO_EXPAND \
  --tags Environment=dev Workstream=edm AppName=customapps Project=EDMCustomApps
```

### Update Secrets After Deployment

After initial deployment, update secrets with real values:

```bash
# Update Artifactory secret
aws secretsmanager put-secret-value \
  --secret-id "av-edm/cicd/streamlit-docker-artifactory" \
  --secret-string '{"username":"223145047","password":"YOUR_REAL_API_KEY"}'

# Update OIDC secret
aws secretsmanager put-secret-value \
  --secret-id "av-edm/cicd/streamlit-OIDC-credentials" \
  --secret-string '{"client_id":"av-edm-streamlit-app-launcher-dev-2","client_secret":"YOUR_REAL_SECRET"}'

# Update Parameter Store
aws ssm put-parameter \
  --name "/av-edm/cicd/dockerhub-token" \
  --value "YOUR_REAL_DOCKERHUB_TOKEN" \
  --type SecureString \
  --overwrite
```

## Environment Configuration

| Setting | DEV | QA | UAT | PROD |
|---------|-----|-----|-----|------|
| VPC CIDR | 10.10.0.0/16 | 10.20.0.0/16 | 10.30.0.0/16 | 10.40.0.0/16 |
| ECS Task CPU | 256 | 256 | 512 | 1024 |
| ECS Task Memory | 512 MB | 512 MB | 1024 MB | 2048 MB |
| Desired Count | 1 | 1 | 2 | 3 |
| Log Retention | 7 days | 14 days | 30 days | 90 days |

## Pipeline Flow

```
Source (GitHub) → Build (Package) → Deploy-DEV (Auto)
                                          ↓
         Deploy-PROD ← Deploy-UAT ← Deploy-QA
         (Approval)    (Approval)   (Approval)
```

## Architecture

```
                    ┌─────────────────────────────────────────────┐
                    │                    VPC                       │
                    │                                              │
    Internet ──────▶│  ┌─────────────────────────────────────┐    │
                    │  │         Public Subnets               │    │
                    │  │            ┌─────────┐               │    │
                    │  │            │   ALB   │               │    │
                    │  └────────────┴────┬────┴───────────────┘    │
                    │                    │                         │
                    │  ┌─────────────────┴───────────────────┐    │
                    │  │         Private Subnets              │    │
                    │  │  ┌───────────┐    ┌───────────┐     │    │
                    │  │  │ ECS Tasks │    │ ECS Tasks │     │    │
                    │  │  │(w/Secrets)│    │(w/Secrets)│     │    │
                    │  │  └───────────┘    └───────────┘     │    │
                    │  └─────────────────────────────────────┘    │
                    │                                              │
                    │  ┌────────┐  ┌────────┐  ┌─────────────┐   │
                    │  │   S3   │  │ Lambda │  │   Secrets   │   │
                    │  │        │  │        │  │   Manager   │   │
                    │  └────────┘  └────────┘  └─────────────┘   │
                    │                                              │
                    │  ┌─────────────────────────────────────┐    │
                    │  │     Parameter Store                  │    │
                    │  │  /av-edm/cicd/dockerhub-*           │    │
                    │  │  /av-edm/cicd/streamlit-*           │    │
                    │  └─────────────────────────────────────┘    │
                    └─────────────────────────────────────────────┘
```

## ECS Task Secrets Integration

The ECS task definition automatically injects secrets from Secrets Manager:

```yaml
Secrets:
  - Name: ARTIFACTORY_USERNAME
    ValueFrom: "arn:aws:secretsmanager:...:av-edm/cicd/streamlit-docker-artifactory:username::"
  - Name: ARTIFACTORY_PASSWORD
    ValueFrom: "arn:aws:secretsmanager:...:av-edm/cicd/streamlit-docker-artifactory:password::"
```

## Contributing

1. Create feature branch from `main`
2. Make changes
3. Test locally with `aws cloudformation validate-template`
4. Create Pull Request
5. Pipeline auto-deploys after merge

## License

Internal use only - GE Aerospace EDM Team
