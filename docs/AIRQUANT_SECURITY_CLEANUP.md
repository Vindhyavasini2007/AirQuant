# AirQuant Security Cleanup

**Date:** 2026-12-12

## Findings

- Git tracked `backend/.env` and `frontend/.env`. Both paths appear in Git history.
- The committed backend environment file contained `GOOGLE_AIR_QUALITY_API_KEY` and `WAQI_TOKEN` values. Values were not displayed during this audit.
- The committed frontend environment file contained `VITE_API_BASE_URL`. This is configuration rather than a secret, but its local loopback URL is unsuitable as a production API address.
- `backend/.env.example` was already tracked. Its values were normalized to safe defaults/placeholders and it now lists the backend variables used by configuration.
- `frontend/.env.example` is added with a local development URL. It contains no credentials.
- No other tracked credential-like files were found in the repository path inventory. This check does not establish that secrets were never copied into unrelated source files or external backups.

## Changes made

- Added ignore rules for `.env` and environment-specific `.env.*` files, while allowing `.env.example` templates.
- Removed `backend/.env` and `frontend/.env` from the Git index only. The local files remain on disk and are ignored by Git.
- Added/normalized safe frontend and backend environment templates containing variable names, local defaults, and placeholder credential values only.
- Did not modify application logic, local credentials, MongoDB, datasets, models, or Git history.

## Credentials to rotate before public deployment

Regenerate and update the local/production secret store for:

- Google Air Quality API key (`GOOGLE_AIR_QUALITY_API_KEY`)
- WAQI token (`WAQI_TOKEN`)
- MongoDB credentials and/or the MongoDB connection credential (`MONGODB_URI`) if it contains credentials or grants access
- Any other credentials found in external copies, CI variables, shell history, or deployment settings

`DATA_GOV_API_KEY` is optional in the current configuration. Rotate it too if a real value has ever been committed or shared.

Do not copy the old values into deployment settings. After rotation, put only the new values into the production secret manager/environment configuration. Keep local `.env` values only if they are still valid and needed for local development; update them manually after rotation.

## Git history assessment

The environment paths were committed in at least one historical commit. Removing them from the current Git index does not remove prior Git blobs. Treat the Google key and WAQI token as exposed and rotate/revoke them before public deployment.

History rewriting is **not required for credential containment once the credentials are revoked and rotated**, and no history rewrite was performed. If policy requires eliminating historical secret blobs, coordinate a repository-wide rewrite and force-push after rotation; this affects all clones and forks and must be planned separately.

## Local configuration check

Both `backend/.env` and `frontend/.env` were verified to remain present after the index-only removal. Their values are intentionally omitted from this report. Existing local working-tree changes outside this security cleanup were left untouched.

## Manual actions before deployment

1. Revoke/rotate the exposed Google Air Quality API key and WAQI token; rotate MongoDB credentials if present in `MONGODB_URI`.
2. Update local `.env` files and production secret settings with the new values without committing either file.
3. Set production `VITE_API_BASE_URL` to the deployed backend origin (it is public frontend configuration, not a secret).
4. Review the repository host’s secret scanning and access history. Decide whether historical blob removal is required by organizational policy.
5. Verify that Git ignores local environment files and includes only `.env.example` templates.
