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
