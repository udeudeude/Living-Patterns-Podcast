# Connect Internet Archive to the Living Patterns podcast (read-only check)

No separate browser login in ChatGPT is required. The Internet Archive session in mobile Safari is fine. Automated uploading should use the Internet Archive's official S3-like credentials in **GitHub Actions encrypted repository secrets**, not an Internet Archive login session or a ChatGPT chat.

## The only user actions, from mobile Safari

1. Open **https://archive.org/account/s3.php** while signed into Archive. If necessary, generate an IA-S3 key pair. There are two values, an **access key** and a **secret key**.
2. Open **https://github.com/udeudeude/Living-Patterns-Podcast/settings/secrets/actions** while signed into GitHub. Use **New repository secret** separately for these values:
   - `IA_ACCESS_KEY_ID`: paste the **access key** from archive.org
   - `IA_SECRET_ACCESS_KEY`: paste the **secret key** from archive.org
3. Tell ChatGPT only **“Archive keys added”**. Never paste passwords, access keys or secret keys into ChatGPT, issues, GitHub source files or screenshots.
4. A deliberately manual **Check Internet Archive account connection (read only)** workflow can be run at https://github.com/udeudeude/Living-Patterns-Podcast/actions/workflows/archive-account-check.yml . Its check installs the official `internetarchive` client and calls `ia configure --check`. It reports only success/failure, not identity or credentials; it does **not** upload files or modify any Archive item or podcast feed.

## Security and integration model

The session cookies in Safari are neither transferable to ChatGPT nor needed for daily production. A custom ChatGPT skill can document Internet Archive commands, but it cannot independently grant logged-in account access; ChatGPT currently has no installed Internet Archive provider connector. The Archive maintainers publish a [Claude Code skill](https://github.com/internetarchive/internet-archive-skills), which is useful implementation guidance but isn't a ChatGPT account connection.

The established connected GitHub integration lets ChatGPT prepare upload scripts and workflows. Only a deliberately authorized workflow on GitHub Actions can read the two repository secrets and use them to call Archive's upload API. Keep the uploader isolated, scope permissions to the minimum possible, prevent logging secrets, and never expose workflow secrets to arbitrary unreviewed pull requests.

After the read-only authentication check is successful, the next separate step is to prepare a deliberately harmless and clearly labeled test audio item, explicitly confirm the planned public upload, and verify metadata, unindexed state, HTTPS, HTTP HEAD/206 range responses, streaming, and item processing. **Never upload unpublished podcast audio as a test.**

No billing card is required for Internet Archive's ordinary free account; user does not agree to supply cards to new services. The existing 10-day listening pilot proceeds independently.

Sources:
- https://archive.org/developers/ias3.html
- https://github.com/internetarchive/internet-archive-skills/blob/main/skills/ia/SKILL.md
- https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets
