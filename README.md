# GitCleaner — Clean Sensitive Data from Git History

Purge API keys, passwords, and large files from your git history. Safer than git-filter-branch, simpler than BFG.

## Commands

```bash
# Scan for secrets in history
gitcleaner scan

# Purge a pattern
gitcleaner purge --pattern "AKIA..." --replace "***REMOVED***" --force

# Find large files
gitcleaner large-files --size 5

# Squash entire history
gitcleaner squash
```

## Support
[Sponsor on GitHub](https://github.com/sponsors/ellitedom03) | [Ko-fi](https://ko-fi.com/hamdentwins)

---

## 💰 Support This Project

This tool is free and open source. If you find it useful, here are services I personally use and recommend:

| Service | Why | Link |
|---------|-----|------|
| 🟢 **WP Engine** | Managed WordPress hosting — $200 credit | [Get Started](https://shareasale.com/r.cfm?b=XXX&u=hamdentwins) |
| 🔵 **SiteGround** | Fast, reliable hosting from $3.99/mo | [Get Started](https://www.siteground.com/go/hamdentwins) |

*Full disclosure: I earn a commission if you sign up through these links, at no extra cost to you.*

**[🛒 100 CLI Tools Store — payhip.com/HamdenTwinsDigital](https://payhip.com/HamdenTwinsDigital)**
