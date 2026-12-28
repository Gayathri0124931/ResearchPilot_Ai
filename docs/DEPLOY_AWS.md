# Deploying on AWS

One EC2 server runs the same Docker Compose setup as your computer, with Caddy in front for HTTPS and a password. EC2 costs money while it runs, so stop the instance when you are not using it.

## 1. Create the server

In the EC2 console, launch an instance with:

- Amazon Linux 2023, type `t3.medium` (PyTorch and the two models need about 4 GB of memory)
- 30 GB of gp3 storage
- a security group that allows ports 80 and 443 from anywhere, and port 22 from your IP address only

Give it an Elastic IP, and point a domain or subdomain at that address with an A record. HTTPS needs a domain.

## 2. Install Docker

```bash
sudo dnf install -y docker git
sudo systemctl enable --now docker
sudo usermod -aG docker ec2-user   # then sign out and in again
```

Then install the Compose and Buildx plugins as described at https://docs.docker.com/compose/install/linux/ and https://github.com/docker/buildx#linux-packages.

## 3. Start the app

```bash
git clone https://github.com/Gayathri0124931/ResearchPilot_Ai.git && cd ResearchPilot_Ai
cp .env.example .env
docker run --rm -it caddy:2-alpine caddy hash-password   # type a password and copy the result
nano .env
```

Fill in the keys and `POSTGRES_PASSWORD`, and add three lines. Keep the single quotes around the hash, because it contains dollar signs:

```bash
DOMAIN=research.example.com
SITE_USER=gayathri
SITE_PASSWORD_HASH='$2a$14$...'
```

```bash
docker compose -f docker-compose.yml -f docker-compose.aws.yml up --build -d
```

Caddy gets a certificate for the domain by itself. Everybody who knows the password uses your Gemini and Tavily quota, so share it with care.

## Before real production use

Add user accounts, move PostgreSQL to RDS, keep the secrets in AWS Secrets Manager, and run the research jobs in a separate worker with a queue such as SQS, so that a restart does not interrupt them.
