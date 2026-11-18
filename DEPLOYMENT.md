
# AutoDoc Deployment

AutoDoc is deployed on an AWS EC2 instance using Docker Compose. Docker images are built and published to GitHub Container Registry (GHCR) through GitHub Actions.

## Prerequisites

- AWS EC2 instance running Ubuntu
- SSH access to the EC2 instance
- Docker and Docker Compose installed on EC2
- Access to the AutoDoc GitHub repository
- GitHub personal access token with `read:packages` permission

## EC2 Setup

### Connect to EC2

1. Navigate to the [AWS Console](https://us-east-2.console.aws.amazon.com/ec2/home?region=us-east-2#Instances:) in the `us-east-2` region.
2. Open **EC2 > Instances** and select the existing AutoDoc instance.
3. Under **Network & Security > Key Pairs**, create a new RSA key pair using the `.pem` format, if you do not already have an authorized SSH key.
4. Download the private key file (for example, `AutoDoc.pem`) and store it securely on your local machine.
5. Generate the corresponding public key from the downloaded private key:

```bash
ssh-keygen -y -f AutoDoc.pem
```

6. Send the generated **public key** to an administrator who already has access to the EC2 instance. The administrator must add it as a new line in `/home/ubuntu/.ssh/authorized_keys`.
7. Return to **EC2 > Instances**, select the AutoDoc instance, and copy its public IPv4 address.

Connect to the EC2 instance using your terminal:

```bash
ssh -i AutoDoc.pem ubuntu@<EC2_PUBLIC_IP>
```

### Verify Docker

Verify the Docker is installed:

```bash
docker --version
docker compose version
sudo systemctl status docker
```

### Configure Deployment Files

The deployment files are stored in `~/autodoc` on the EC2 instance.

```bash
cd ~/autodoc
```

The following files are required:

- `AutoDocCompose.yml`
- `AutoDocCompose.release.yml`
- `.env.docker`

The Compose files must be updated on EC2 if the repository's deployment configuration changes.

Create `.env.docker` using `.env.docker.example` as a reference and configure the required environment variables and credentials.

## GitHub Container Registry

The frontend, backend, and provisioner images are published to GHCR.

Images are stored at:

```text
ghcr.io/jumping-spoon-29/autodoc-frontend
ghcr.io/jumping-spoon-29/autodoc-backend
ghcr.io/jumping-spoon-29/autodoc-provisioner
```

Each image is tagged with the Git commit SHA.

### Authenticate to GHCR

Authenticate Docker on EC2 using a GitHub account with permission to download the packages:

```bash
sudo docker login ghcr.io
```

Enter your GitHub username and a personal access token with the required package permissions. Use the token instead of your GitHub account password.

## Manual Deployment

### Select Docker Image Version

From the deployment directory:

```bash
cd ~/autodoc
export AUTODOC_IMAGE_TAG=<COMMIT_SHA>
```

Replace `<COMMIT_SHA>` with the SHA of a commit whose Docker images have been successfully published to GHCR.

### Pull Docker Images

```bash
sudo AUTODOC_IMAGE_TAG="$AUTODOC_IMAGE_TAG" docker compose \
  --env-file .env.docker \
  -f AutoDocCompose.yml \
  -f AutoDocCompose.release.yml \
  pull
```

### Start Containers

```bash
sudo AUTODOC_IMAGE_TAG="$AUTODOC_IMAGE_TAG" docker compose \
  --env-file .env.docker \
  -f AutoDocCompose.yml \
  -f AutoDocCompose.release.yml \
  up -d --no-build
```

The release configuration uses prebuilt GHCR images rather than building application images on EC2.

## Verify Deployment

Check the status of all containers:

```bash
sudo docker compose \
  --env-file .env.docker \
  -f AutoDocCompose.yml \
  -f AutoDocCompose.release.yml \
  ps -a
```

Expected behavior:

- `frontend` — Running
- `backend` — Running and healthy
- `docassemble` — Running
- `credentials` — Exits after completing setup
- `provisioner` — Exits after completing provisioning

## CI/CD

AutoDoc uses GitHub Actions to automate testing, image publishing, and deployment.

The workflow is defined in `.github/workflows/ci-cd.yml`.

### Pull Requests

Pull requests targeting `main` run:

- Backend tests
- Database migration checks
- Docker image build checks

### Push to Main

When changes are pushed or merged into `main`, GitHub Actions:

1. Runs backend, database, and frontend checks.
2. Builds the Docker images.
3. Publishes the frontend, backend, and provisioner images to GHCR.
4. Connects to the EC2 instance through SSH.
5. Pulls the new images using the commit SHA.
6. Runs Docker Compose to update the application.

### GitHub Secrets

The deployment workflow requires the following GitHub Actions secrets:

- `EC2_HOST` — EC2 public IP address or hostname
- `EC2_USERNAME` — SSH username
- `EC2_SSH_KEY` — Private SSH key used by GitHub Actions
- `EC2_HOST_FINGERPRINT` — SSH host fingerprint for verification
