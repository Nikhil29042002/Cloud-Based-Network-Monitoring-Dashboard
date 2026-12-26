# EC2 deployment runbook

This is a deployment plan. No resources have been created.

1. Budget for compute, storage, snapshots, traffic and public IP. Start evaluation with an Ubuntu LTS x86-64 instance with 2 vCPUs, 4–8 GiB RAM and 40+ GiB encrypted EBS. Size using actual retention and query load. Use an IAM role for backups. Restrict SSH to a trusted management address or use Session Manager. Allow inbound TCP 80 and 443 for a public HTTPS proxy. Keep 3000, 8000 and 5432 private. Review [AWS security groups](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-security-groups.html).
2. Follow [Docker's Ubuntu installation](https://docs.docker.com/engine/install/ubuntu/) to configure its signed apt repository. Install with `sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin python3`. Verify with `sudo docker compose version`.
3. Copy reviewed source without .env or local data. Run `umask 077 && python3 scripts/setup.py`. Set ORIGIN to the exact HTTPS origin, SECURE=true and provision private account emails before first seed. Keep credentials in restricted storage. Changing seed values later does not rotate existing accounts. Run `sudo docker compose up --build -d`. The named data volume survives normal restarts. Keep the same Compose project name across releases.
4. Point DNS at the instance. Install Caddy on the host and configure the site below using your domain. Validate and reload Caddy, verify certificate issuance and check both sockets through HTTPS. [Automatic HTTPS prerequisites](https://caddyserver.com/docs/automatic-https)

```caddy
monitor.example.org {
    reverse_proxy 127.0.0.1:3000
}
```

5. Run `sudo docker compose ps`, inspect `sudo docker compose logs --tail 100 api simulator` and check local /ready. Track free space, CPU, memory, request errors, backup age and simulation.updated freshness. Alert separately on stale simulation because process liveness alone cannot detect it.
6. Schedule encrypted off-host backups. From the project folder on Linux run `sudo docker compose exec -T db pg_dump -U pulse -Fc pulse > /secure-backups/pulse-$(date +%F).dump` using a protected directory and adjusted DB names. Test pg_restore against an isolated database. Back up secrets separately. Never commit backups.
7. Before updates record the running revision and back up. Test the target revision, run `sudo docker compose up --build -d`, check migrations and health, and smoke test. Restore the previous revision and compatible backup if needed. Avoid destructive downgrades.
8. Stop temporarily with `sudo docker compose stop`. For retirement verify backups, run `sudo docker compose down`, then review instance termination, EBS volumes, snapshots, DNS and allocated addresses separately. Retained resources can incur charges.

Before public traffic add managed per-client throttling, secret rotation, dependency review, centralized monitoring and recovery drills. The bundled stack targets a single-host portfolio demonstration.