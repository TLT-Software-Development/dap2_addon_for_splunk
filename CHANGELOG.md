# Changelog

## Unreleased (December 2026): dependency security updates (not deployed yet)

The node.js scripts' dependencies (committed in `bin/DAP-nodescripts-beta-main/node_modules`) now match
[DAP-nodescripts-beta](https://github.com/pgoldweic/DAP-nodescripts-beta):

- axios 0.27.2 → 0.34.0 (`package.json` now pins `^0.34.0` instead of `*`), with form-data 4.0.0 → 4.0.6 and the small
  helper packages they need.
- follow-redirects 1.15.1 → 1.16.3 (GHSA-r4q5-vmmm-2653: older versions could forward custom authentication headers,
  such as the DAP bearer token, to a different domain when following a redirect).
- lodash 4.17.21 → 4.18.1, jws 3.2.2 → 3.2.3, jwa 1.4.1 → 1.4.2.

All of them are plain JavaScript. The only native modules (bufferutil, utf-8-validate) are unchanged, ship N-API builds
that work with any Node version, and are not loaded by the scripts. `npm audit` reports no vulnerabilities, and
`npm test` passes on Node 22. Production runs the bundled Node v24 on Linux, where these packages have not been tested
yet. After deploying, check in dap2.log that the first runs end with exit code 0 (END line), log their
`DAP request summary` line, and show no `Cannot find module` errors (which would mean node_modules was not copied
completely).

**Deployment status (Dec 4):** not deployed. Whether and when to deploy is still to be decided with the Splunk admin.
Only `bin/DAP-nodescripts-beta-main/package.json`, `package-lock.json` and the whole `node_modules` folder change:
send them as a single zip file (files sent one by one over Teams were renamed in November, e.g. `dapClient (1).js`, so
the old scripts kept running). When deployed, move this entry under a release number and record the date.

**Keeping the scripts in sync:** the node.js scripts are maintained in
[DAP-nodescripts-beta](https://github.com/pgoldweic/DAP-nodescripts-beta). Their dependencies there are kept up to date
by Dependabot pull requests merged on GitHub, so pull before pushing in either repository, and bring dependency changes
over to this add-on afterwards.

## 2.0.0 (December 2026): bundled Node.js; this repository is now the Northwestern version

Splunk no longer hosts the original add-on repository (splunk/dap2_addon_for_splunk). This repository
(TLT-Software-Development/dap2_addon_for_splunk) is now the maintained version, and holds the add-on as deployed in
production at Northwestern since November 2026.

- **Bundled Node.js:** `bin/dap2_input.py` now runs the node.js scripts with a Node.js binary bundled in the add-on
  (`linux_x86_64/bin/node`, `linux_aarch64/bin/node` or `windows_x86_64/bin/node.exe`, by platform) instead of the
  `node` on the PATH. It logs an error in dap2_input.log when the binary or the script is missing, the platform is not
  supported, or dap2_type is invalid, and builds its paths with `os.path`. The binaries are not kept in git (see the
  README section "Bundled Node.js"). Production bundles Node.js v24.19.0 for Linux x86_64.
- Version 2.0.0 in `VERSION`, `app.manifest`, `default/app.conf`, `globalConfig.json` and `static/openapi.json`.
- **Kept out of git:** `bin/DAP-nodescripts-beta-main/.env` is no longer tracked (only `.env.example` is). Every value
  in it has a fallback in the scripts, and the add-on passes its settings and credentials as arguments. `.gitignore` now
  also excludes the Node.js binaries, the `local` folder and `metadata/local.meta` that Splunk creates on the server
  (they hold the inputs' settings and encrypted credentials), Python caches, `.DS_Store` and Eclipse files.

## November 2026: rate-limit (429) fix and clearer logs

The node.js scripts in `bin/DAP-nodescripts-beta-main` are kept in sync with
[DAP-nodescripts-beta](https://github.com/pgoldweic/DAP-nodescripts-beta), whose CHANGELOG has more details.

### Rate limits (Nov 23)
- **Root cause of the 429 errors:** `dap2_input.py` passes every setting as a command line argument (i.e. as a string),
  and the scripts compared `maxSimultaneousQueries` with `===` when grouping tables, so all tables ended up in a single
  group and were retrieved at the same time. The scripts now convert `sleepMilliseconds` and `maxSimultaneousQueries` to
  numbers.
- **New `dapClient.js`:** every DAP API request goes through it. It limits the number of requests in flight across the
  whole run (`dap_maxConcurrentRequests`, default 10, raised from 3 on Nov 25), spaces requests out, and when DAP answers
  with a 429 it pauses ALL requests for the time given in the Retry-After header before retrying. Optional settings can
  go in `bin/DAP-nodescripts-beta-main/.env` (see the README).
- The client secret is no longer written to dap2.log, and errors are logged in a short form that never includes
  credentials or auth tokens.

### Logging (Nov 25)
- **`dap2_input.py`:** the scripts' output (stdout and stderr, in the order written) now goes to dap2.log while each
  script runs. Before, it was written all at once after the script ended (all of stdout, then all of stderr), so Splunk
  could not tell when lines were written. dap2_input.log records when each run starts and its exit code. The separate
  `node --version` line was dropped.
- **New `runLog.js`:** every line in dap2.log starts with an ISO (UTC) timestamp, and each run is framed by
  `=== <script> run START (pid, node version) ===` and `=== <script> run END (pid, exit code, duration) ===` lines.
- The `DAP request summary` line names the run: `DAP request summary (incrementals run completed): ...` or
  `(snapshots run completed)`.

### Tests
`npm test` in `bin/DAP-nodescripts-beta-main` runs the scripts against a local mock DAP server (no requests are sent to
DAP). See the `test` folder.

### Deployment status (Nov 26)
- The deployed add-on now bundles its own node binary (Splunk no longer provides node), and its `dap2_input.py` was
  restructured for that, so it differs from the one in this repository. The deployed add-on was first updated with the
  Nov 23 changes. The Nov 25 changes were then applied to a copy of it: its `dap2_input.py` got the same logging change
  as above (its bundled node code was left as is), and the node scripts, `dapClient.js` and `runLog.js` were replaced by
  the versions in this repository. That copy was sent to the Splunk admin for deployment.
- **Done in 2.0.0 (Dec 4):** this repository was updated from the deployed add-on (bundled node support).
- **Possible improvement:** pass the client secret to node through an environment variable instead of a command line
  argument (other processes on the server can see command line arguments).
