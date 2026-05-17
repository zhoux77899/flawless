# CLI and Developer Tools

Use for command-line tools, formatters, package managers, local emulators, test runners, and developer productivity tools.

## Recommended Shape

1. What workflow the tool improves.
2. Install by platform or package manager.
3. First command that proves it works.
4. Common commands.
5. Configuration file and defaults.
6. Shell/CI integration.
7. Troubleshooting, development, license.

## Details That Matter

- Show command input and expected output when feasible.
- Document config file names and locations from repo evidence.
- Separate global install, local project usage, and source build.
- If the tool wraps another service, document offline/online behavior.
- For test tools, explain fixtures, snapshots, golden files, and update commands.

## Agent Notes Policy

Default to `omit`; developer tools are already agent-friendly when commands and fixtures are clear. Link to `AGENTS.md` if it exists.

## Verify From Repo

- Binary or console script name.
- Exit-code behavior only if documented.
- Install channels and package names.
- Snapshot or fixture update commands.

## Avoid

- Invented command aliases.
- Hiding destructive commands in quick start.
- Treating config examples as defaults without evidence.
