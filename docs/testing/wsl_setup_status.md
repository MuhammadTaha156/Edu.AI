# WSL2 + Ubuntu setup status

> **SUPERSEDED (December 13, 2026).** Development continues on Windows with Python 3.14.10. All WSL, Ubuntu,
> Linux and Docker work was stopped by instruction. Nothing below is being pursued. ML-dependent work is pending
> until a safe solution is agreed. The WSL 3.0.5 package and the Virtual Machine Platform feature enabled during
> the attempt were left as they are, and no Windows feature was changed afterwards.

**Status at the time of writing: paused. A Windows restart was required before Ubuntu could be installed.** The Linux environment checks were not run.

## What was done

| Step | Result |
|---|---|
| Elevation and hardware pre-check | Shell was not elevated. CPU firmware flag read `False`, hypervisor present `True`. |
| `wsl.exe --install -d Ubuntu --no-launch` (official Microsoft method) | Ran. A Windows administrator prompt was accepted. |
| Windows Subsystem for Linux package | **Installed**, version 3.0.5 |
| Windows optional component "Virtual Machine Platform" | **Enabled**, but "changes will not be effective until the system is rebooted" |
| Ubuntu distribution | **Not installed.** The step ended with "The requested operation requires elevation". |
| `wsl.exe --status` after the attempt | Reports "WSL2 is unable to start since virtualization is not enabled on this machine" and "no installed distributions". Most likely cause: the pending restart. If it persists after restarting, CPU virtualization is switched off in the BIOS/UEFI. |

## What was not changed

Smart App Control and every other Windows security setting; Python 3.14.10, 3.15.2 and 3.12.10; the Windows `backend/venv` and the old 3.15 venv; PRD.MD, `design-preference/`, `frontend/`, `implementation_plan.md`; MongoDB configuration. No backend scaffolding. No Phase 2 work.

## Steps for the user

1. Save your work and restart Windows (Start > Power > Restart).
2. After the restart, open a normal PowerShell window and run: `wsl.exe --install -d Ubuntu --no-launch` and accept the administrator prompt.
3. Check: `wsl.exe -l -v` should list Ubuntu with VERSION 2.
4. If step 2 or 3 says virtualization is not enabled: restart into the BIOS/UEFI setup, enable **Intel Virtualization Technology (VT-x)** or **AMD SVM Mode**, save, and boot. Verify in Task Manager > Performance > CPU > "Virtualization: Enabled". Then repeat step 2.
5. Tell me to continue.

## What happens next (after your confirmation)

1. Create a normal Linux user without asking you for a password, set it as the default user.
2. Create a separate Linux virtual environment inside the Linux home folder (not on `/mnt/e`, which is slow), not reusing the Windows `backend/venv`.
3. Install only the nine required packages and their dependencies there.
4. Run the full check (`backend/scripts/check_env.py`) from the project folder through `/mnt/e/...`.
5. Save results, package versions and any errors in `docs/testing/`.

**Open question for step 2:** Ubuntu's own Python version is usually not 3.14. Using it is simplest. Using 3.14 inside Ubuntu needs an extra package source. Tell me which you prefer, or I will use Ubuntu's default and record the version.
