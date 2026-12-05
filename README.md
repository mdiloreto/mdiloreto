# Hi, I'm Mateo 👋

Cloud and DevOps engineer, developer and educator. I work on cloud infrastructure, Kubernetes and automation across Google Cloud, AWS and Azure, and I build small tools out of everyday friction. I write about how they work on **[mateo.build](https://mateo.build/en/)**.

**Stack:** Google Cloud · AWS · Azure · Kubernetes · Helm · Terraform · Ansible · GitHub Actions · Cloud Build · Python · TypeScript · Go · Bash

## Cloud and DevOps

- **[poc-ansible-haproxy-echoserver-nginx](https://github.com/mdiloreto/poc-ansible-haproxy-echoserver-nginx)** — Terraform modules provision a GCP VM and network, and Ansible roles deploy HAProxy routing to echoserver and nginx containers, with a GitHub Actions workflow for the Terraform.
- **[mb_project_01-ci_cd_in_azure](https://github.com/mdiloreto/mb_project_01-ci_cd_in_azure)** — Modular Terraform for a container CI/CD pipeline on Azure: ACR with webhooks, App Service, Key Vault and storage, plus sample workflows and tests.
- **[eduit-gke-lab-04](https://github.com/mdiloreto/eduit-gke-lab-04)** — A teaching lab (in Spanish) for blue-green and canary deployments on GKE with Cloud Build pipelines and Kubernetes manifests.
- **[helm-install-eks-pod-identity-guide](https://github.com/mateo-di/helm-install-eks-pod-identity-guide)** — Step-by-step scripts that set up RDS IAM authentication, S3 and an EKS Pod Identity role, then install an application with Helm.
- **[terraform-google-cloud_build-private-worker_pool](https://github.com/mdiloreto/terraform-google-cloud_build-private-worker_pool)** — Terraform for a Cloud Build private worker pool connected to your VPC through service networking peering.
- **[terraform-google-pga-private-dns-records](https://github.com/mdiloreto/terraform-google-pga-private-dns-records)** — Terraform module for Private Google Access: private DNS records and routing to reach Google APIs from a VPC.

## Working with coding agents

Lately much of that everyday friction comes from coding agents: running several at once, knowing which one is waiting for me, and keeping accounts, tokens and logs under control.

- **[gh-autoaccount](https://github.com/mdiloreto/gh-autoaccount)** — Picks the right GitHub account per directory or repository owner, for terminals and local agents, without switching the global account. · [How it works](https://mateo.build/en/blog/gh-autoaccount-account-routing-agents/)
- **[herdr-spawn](https://github.com/mateo-di/herdr-spawn)** — Launches Claude Code, Codex or OpenCode as quiet lanes, each in its own worktree, with a board that tells me which one finished. · [Post](https://mateo.build/en/blog/coordinating-coding-agents-lanes-herdr-spawn/)
- **[hierarchical-implementation](https://github.com/mateo-di/hierarchical-implementation)** — A Claude Code skill and hook that make worker subagents write the code, while the main session briefs, reviews and integrates.
- **[claude-session-ledger](https://github.com/mateo-di/claude-session-ledger)** — Logs every Claude Code session per project with hooks and has a spend-capped model write the day's entry, in Markdown that opens in Obsidian. · [Post](https://mateo.build/en/blog/claude-session-ledger/)
- **[opencode-session-auto-title](https://github.com/mdiloreto/opencode-session-auto-title)** — Batch-renames OpenCode sessions with AI-generated titles.

## Herdr App

- **[herdr-glass](https://github.com/mdiloreto/herdr-glass)** — The translucent layout I use every day: agents sorted by state, changes and pull requests beside them, and the mods behind it. · [Post](https://mateo.build/en/blog/herdr-glass-translucent-layout-coding-agents/)
- **[usage-insights](https://github.com/mdiloreto/usage-insights)** — My fork of a Herdr token dashboard that adds every machine where my agents run, with a collector for Linux hosts. · [Post](https://mateo.build/en/blog/usage-insights-token-dashboard-herdr/)
- **[herdr-agent-names](https://github.com/mdiloreto/herdr-agent-names)** — Automatic tab titles and pane headers for Herdr App, on local and remote machines.

## Linux and everyday tooling

- **[linux-ubuntu-install-devtools-script](https://github.com/mdiloreto/linux-ubuntu-install-devtools-script)** — Developer tool installers for Ubuntu/Debian, Arch and macOS, with dry-run and unattended modes, checked in CI.
- **[excel-graph-safe-edit](https://github.com/mdiloreto/excel-graph-safe-edit)** — A TypeScript CLI for backup-first Excel edits and verified uploads through Microsoft Graph.
- **[hyprland-workspace-autostart](https://github.com/mdiloreto/hyprland-workspace-autostart)** — A Hyprland hook that launches your chosen apps when an empty workspace is created.

## Teaching

Since 2023 I've taught DevOps, Azure and Google Cloud with Educación IT, Aprender.it, ConoSur.Tech and MUG. Teaching keeps me asking better questions, and writing down the answers.

---

📝 [mateo.build](https://mateo.build/en/) · 🇦🇷 [Leer en español](https://mateo.build/es/) · 🌐 [mateodiloreto.com](https://mateodiloreto.com)
