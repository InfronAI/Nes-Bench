"""Claude Code agent variant that installs from npm instead of downloads.claude.ai.

downloads.claude.ai is unreachable from this network (direct and via the
container DNS override), while registry.npmjs.org works. Everything else
(model routing, trajectory conversion, run command) is inherited unchanged
from Harbor's built-in ClaudeCode agent.
"""

from harbor.agents.installed.claude_code import ClaudeCode
from harbor.environments.base import BaseEnvironment


class ClaudeCodeNpm(ClaudeCode):
    # apt + npm download several hundred MB of native binaries on this
    # network; the stock 360s setup budget is too tight even at 3x.
    DEFAULT_SETUP_TIMEOUT_SEC = 1200.0

    @staticmethod
    def name() -> str:
        # Keep the built-in name so options, auth resolution, and trajectory
        # handling stay identical to the stock claude-code agent.
        return "claude-code"

    async def install(self, environment: BaseEnvironment) -> None:
        if await self.is_requested_version_installed(environment):
            self.logger.debug(
                "Claude Code is already available at the requested version"
            )
            return

        await self.ensure_system_dependencies(
            environment, ("curl", "bash", "nodejs", "npm", "procps")
        )
        target = self._version or "latest"
        # The npm wrapper package ships bin/claude.exe as a placeholder that
        # its postinstall overwrites with the platform-native binary. Debian's
        # npm 9 pulls every platform's optional dependency (~2 GB) and does
        # not create the global bin link, so restrict the install to this
        # container's platform, run the postinstall defensively, and link
        # `claude` ourselves. All NES-Bench task images are linux/arm64 or
        # linux/amd64 glibc; detect the arch so both work.
        await self.exec_as_agent(
            environment,
            command=(
                "set -euo pipefail; "
                'case "$(uname -m)" in '
                '  aarch64|arm64) cpu=arm64 ;; '
                '  x86_64) cpu=x64 ;; '
                '  *) echo "unsupported arch: $(uname -m)" >&2; exit 1 ;; '
                "esac; "
                f"npm install -g @anthropic-ai/claude-code@{target} "
                '--no-fund --no-audit --os=linux --cpu="$cpu" --libc=glibc && '
                'pkg="$(npm prefix -g)/lib/node_modules/@anthropic-ai/claude-code" && '
                'if head -c 100 "$pkg/bin/claude.exe" | grep -q "native binary not installed"; then '
                '  (cd "$pkg" && node install.cjs); '
                "fi && "
                'mkdir -p "$HOME/.local/bin" && '
                'ln -sf "$pkg/bin/claude.exe" "$HOME/.local/bin/claude" && '
                'echo \'export PATH="$HOME/.local/bin:$PATH"\' >> ~/.bashrc && '
                'export PATH="$HOME/.local/bin:$PATH" && '
                "claude --version"
            ),
        )