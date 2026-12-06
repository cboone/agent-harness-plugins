# GitHub release settings

For new GitHub repositories, enable immutable releases and configure an active release-tag ruleset. The ruleset allows creating matching tags and blocks moving or deleting them, with no bypass actors.

Release steps must attach every file before publishing. Immutable releases refuse later uploads. For workflows that upload separately, create a draft, attach every asset, then publish it. For automated releases, verify that the workflow supplies all files before publishing and does not try to upload files again on a published release.

## Check the current settings

Confirm the GitHub destination and set `RELEASE_REPO` to its `OWNER/REPO`. Use the release workflow's actual tag glob or the intended publishing convention, defaulting to `v*` when no convention is established. For multiple release patterns, include each under `conditions.ref_name.include`.

```bash
gh api --method GET "repos/${RELEASE_REPO}/immutable-releases"
gh api --method GET --paginate "repos/${RELEASE_REPO}/rulesets"
```

- For immutable releases, look for `enabled: true`. A 404 means disabled only after confirming the repository exists and the current credentials have Administration read access. If either is uncertain, report that the setting could not be verified.
- For tag protection, inspect the applicable ruleset details with `gh api --method GET "repos/${RELEASE_REPO}/rulesets/RULESET_ID"`. Look for active tag protection covering the release patterns with both `update` and `deletion`, an explicitly empty `bypass_actors` list, and no rules that block new release tags. Check for exclusions that remove release tags from coverage. The list endpoint includes inherited rulesets by default. For an inherited ruleset, follow its API self link to read its details. If permissions omit bypass actors or a request fails, report what could not be verified.

## Apply missing settings to a new repository

If the GitHub repository does not exist yet, give the user the commands for the intended destination and report setup as pending until the repository is created. If it exists, inspect it first. Show the exact repository, tag patterns, and missing settings, then ask for explicit approval before changing settings. Skip settings already verified. If a request fails, report which settings were applied and which still need attention.

Enable immutable releases:

```bash
gh api --method PUT "repos/${RELEASE_REPO}/immutable-releases"
```

Save the following JSON as `release-tag-ruleset.json` outside the repository. Replace `v*` with the confirmed release pattern if it differs. Keep the `refs/tags/` prefix on each pattern.

```json
{
  "name": "Protect release tags",
  "target": "tag",
  "enforcement": "active",
  "bypass_actors": [],
  "conditions": {
    "ref_name": {
      "include": ["refs/tags/v*"],
      "exclude": []
    }
  },
  "rules": [
    { "type": "update", "parameters": { "update_allows_fetch_and_merge": false } },
    { "type": "deletion" }
  ]
}
```

Create the rule if it is missing:

```bash
gh api --method POST "repos/${RELEASE_REPO}/rulesets" --input /path/to/release-tag-ruleset.json
```

If the repository already has a dedicated release-tag ruleset that needs correction, review its conditions and rules with the user. With approval, use the same payload and `gh api --method PUT "repos/${RELEASE_REPO}/rulesets/RULESET_ID" --input /path/to/release-tag-ruleset.json` for that repository-owned ruleset. If the existing rule also protects other refs or comes from an organization, report it for separate review before proposing changes to it.

Repeat the read-only checks to verify the result.
