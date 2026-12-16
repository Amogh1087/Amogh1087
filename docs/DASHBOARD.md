# Dashboard: first run and data handling

1. Upload `scripts/`, `.github/workflows/update-dashboard.yml`, `data/` (created by the first successful run), and `assets/id-dashboard.svg` to the default branch.
2. Open Actions, choose **Update dashboard**, then **Run workflow**.
3. Check the log for API errors. A failed request is reported and does not erase a previously successful value.
4. Verify each value against your GitHub profile:
   - **Public repositories:** account-level public repository count; includes public forks.
   - **Contributions:** contribution total for the past year, subject to the token's GraphQL access.
   - **Stars:** stars on repositories owned by Amogh1087, excluding forks.
   - **Languages:** byte-weighted language totals across those same non-fork repositories; may include collaborators' code.
5. If a value is still **Unavailable**, no successful value has yet been stored for that statistic. Check the workflow log and repository Actions permissions.
6. If the push fails, check that Actions has read/write access to repository contents and that branch protection permits the workflow bot to push.

## Failure and update-date behaviour

The script stores last-successful values in `data/dashboard-state.json`. If an individual API request fails, its previous value is retained while other successful statistics can still update. If all requests fail and no prior data exists, the script exits without inventing values. The displayed update date changes only when at least one stored statistic changes; temporary API failures alone do not advance it.

The dashboard's star and language totals intentionally exclude forks. Language totals can include team members' code in collaborative repositories and must not be read as individual authorship.
