#!/usr/bin/env bash
set -euo pipefail

# Usage:
#   source ./set-up-test-manager.sh
# or:
#   ./set-up-test-manager.sh
#
# The script writes docker/.env so docker compose can pick up user-specific values.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOCKER_DIR="$SCRIPT_DIR/docker"
ENV_FILE="$DOCKER_DIR/.env"

CURRENT_USER="${SUDO_USER:-${USER:-}}"
if [[ -z "$CURRENT_USER" ]]; then
	CURRENT_USER="$(id -un)"
fi
CURRENT_HOME="$(getent passwd "$CURRENT_USER" | cut -d: -f6)"
CURRENT_HOME="${CURRENT_HOME:-/home/$CURRENT_USER}"
POLLUX_PATH_DEFAULT="$SCRIPT_DIR/PolluxTestManager/pollux"
POLLUX_REPO_URL_DEFAULT="git@github.com:bos-semi/pollux.git"
POLLUX_RUN_TIMEOUT_DEFAULT="300"
API_HOST_DEFAULT="0.0.0.0"
API_PORT_DEFAULT="8082"
CODEBEAMER_USERNAME_DEFAULT="SQEngineer"
CODEBEAMER_PASSWORD_DEFAULT="qwer1234!"

detect_server_ip() {
	local detected_ip=""
	detected_ip="$(hostname -I 2>/dev/null | awk '{print $1}')"
	if [[ -n "$detected_ip" ]]; then
		printf "%s" "$detected_ip"
		return
	fi

	detected_ip="$(ip route get 1.1.1.1 2>/dev/null | awk '/src/ {for (i = 1; i <= NF; ++i) if ($i == "src") {print $(i + 1); exit}}')"
	if [[ -n "$detected_ip" ]]; then
		printf "%s" "$detected_ip"
		return
	fi

	printf "%s" "127.0.0.1"
}

SERVER_IP_DEFAULT="$(detect_server_ip)"

prompt_with_default() {
	local prompt="$1"
	local default_value="$2"
	local value=""
	read -r -p "$prompt [$default_value]: " value
	if [[ -z "$value" ]]; then
		printf "%s" "$default_value"
	else
		printf "%s" "$value"
	fi
}

ensure_pollux_checkout() {
	local repo_path="$1"
	local repo_url="$2"

	if [[ -d "$repo_path/.git" ]]; then
		echo "Using existing Pollux repository: $repo_path"
		return
	fi

	if [[ -d "$repo_path" ]] && [[ -n "$(find "$repo_path" -mindepth 1 -maxdepth 1 -print -quit 2>/dev/null)" ]]; then
		echo "Error: Pollux path exists but is not a git repository: $repo_path"
		echo "Clean the directory or point POLLUX_HOST_PATH to an existing Pollux checkout."
		exit 1
	fi

	mkdir -p "$(dirname "$repo_path")"
	echo "Preparing Pollux repository at: $repo_path"
	if [[ "$repo_url" =~ ^https?:// ]]; then
		echo "Git may prompt for GitHub credentials if this repository is not publicly accessible."
		echo "Use your GitHub username and a personal access token when prompted."
	fi

	if ! git clone "$repo_url" "$repo_path"; then
		echo "Error: failed to clone Pollux repository from $repo_url"
		exit 1
	fi

}

SELECTED_USER="$CURRENT_USER"

if ! id "$SELECTED_USER" >/dev/null 2>&1; then
	echo "Error: user '$SELECTED_USER' does not exist on this system."
	exit 1
fi

SELECTED_UID="$(id -u "$SELECTED_USER")"
SELECTED_GID="$(id -g "$SELECTED_USER")"
RESOLVED_HOME="$(getent passwd "$SELECTED_USER" | cut -d: -f6)"

if [[ -z "$RESOLVED_HOME" ]]; then
	echo "Error: could not resolve home directory for user '$SELECTED_USER'."
	exit 1
fi

echo "Resolved home for '$SELECTED_USER': $RESOLVED_HOME"
SELECTED_HOME="$(prompt_with_default "Enter LOCAL_HOME" "$RESOLVED_HOME")"
SELECTED_POLLUX_PATH="$(prompt_with_default "Enter POLLUX_HOST_PATH" "$POLLUX_PATH_DEFAULT")"
SELECTED_POLLUX_REPO_URL="$(prompt_with_default "Enter POLLUX_REPO_URL" "$POLLUX_REPO_URL_DEFAULT")"
SELECTED_SERVER_IP="$SERVER_IP_DEFAULT"
SELECTED_API_HOST="$(prompt_with_default "Enter API_HOST" "$API_HOST_DEFAULT")"
SELECTED_API_PORT="$(prompt_with_default "Enter API_PORT" "$API_PORT_DEFAULT")"
SELECTED_POLLUX_RUN_TIMEOUT="$(prompt_with_default "Enter POLLUX_RUN_TIMEOUT (seconds, 0=wait forever)" "$POLLUX_RUN_TIMEOUT_DEFAULT")"
SELECTED_CODEBEAMER_USERNAME="$(prompt_with_default "Enter CODEBEAMER_USERNAME" "$CODEBEAMER_USERNAME_DEFAULT")"
SELECTED_CODEBEAMER_PASSWORD="$(prompt_with_default "Enter CODEBEAMER_PASSWORD" "$CODEBEAMER_PASSWORD_DEFAULT")"

export LOCAL_USER="$SELECTED_USER"
export LOCAL_UID="$SELECTED_UID"
export LOCAL_GID="$SELECTED_GID"
export LOCAL_HOME="$SELECTED_HOME"
export POLLUX_HOST_PATH="$SELECTED_POLLUX_PATH"
export POLLUX_REPO_URL="$SELECTED_POLLUX_REPO_URL"
export SERVER_IP="$SELECTED_SERVER_IP"
export API_HOST="$SELECTED_API_HOST"
export API_PORT="$SELECTED_API_PORT"
export POLLUX_RUN_TIMEOUT="$SELECTED_POLLUX_RUN_TIMEOUT"
export CODEBEAMER_USERNAME="$SELECTED_CODEBEAMER_USERNAME"
export CODEBEAMER_PASSWORD="$SELECTED_CODEBEAMER_PASSWORD"

mkdir -p "$DOCKER_DIR"
cat > "$ENV_FILE" <<EOF
LOCAL_USER=$LOCAL_USER
LOCAL_UID=$LOCAL_UID
LOCAL_GID=$LOCAL_GID
LOCAL_HOME=$LOCAL_HOME
POLLUX_HOST_PATH=$POLLUX_HOST_PATH
POLLUX_REPO_URL=$POLLUX_REPO_URL
SERVER_IP=$SERVER_IP
API_HOST=$API_HOST
API_PORT=$API_PORT
POLLUX_RUN_TIMEOUT=$POLLUX_RUN_TIMEOUT
CODEBEAMER_USERNAME=$CODEBEAMER_USERNAME
CODEBEAMER_PASSWORD=$CODEBEAMER_PASSWORD
EOF

echo "Exported environment variables for Test Manager:"
echo "  LOCAL_USER=$LOCAL_USER"
echo "  LOCAL_UID=$LOCAL_UID"
echo "  LOCAL_GID=$LOCAL_GID"
echo "  LOCAL_HOME=$LOCAL_HOME"
echo "  POLLUX_HOST_PATH=$POLLUX_HOST_PATH"
echo "  POLLUX_REPO_URL=$POLLUX_REPO_URL"
echo "  SERVER_IP=$SERVER_IP"
echo "  API_HOST=$API_HOST"
echo "  API_PORT=$API_PORT"
echo "  POLLUX_RUN_TIMEOUT=$POLLUX_RUN_TIMEOUT"
echo "  CODEBEAMER_USERNAME=$CODEBEAMER_USERNAME"
echo "  CODEBEAMER_PASSWORD=$CODEBEAMER_PASSWORD"
echo
echo "Written: $ENV_FILE"

cat << "EOF"
   (\___/)     (\___/)     (\___/) 
  (  o o  )   (  o o  )   (  o o  )
  /   ^   \   /   ^   \   /   ^   \
 (  (___)  ) (  (___)  ) (  (___)  ) 
  \_______/   \_______/   \_______/

EOF

echo "Preparing runtime directories..."
mkdir -p "$SCRIPT_DIR/logs" "$SCRIPT_DIR/web_ui_output"
ensure_pollux_checkout "$SELECTED_POLLUX_PATH" "$SELECTED_POLLUX_REPO_URL"
cd "$SELECTED_POLLUX_PATH"
git fetch origin

if git show-ref --verify --quiet refs/heads/develop; then
	git checkout develop
	git pull --ff-only origin develop
elif git show-ref --verify --quiet refs/remotes/origin/develop; then
	git checkout -b develop --track origin/develop
else
	echo "Error: origin/develop does not exist in $SELECTED_POLLUX_PATH"
	exit 1
fi

echo "Setup complete. Handing off to docker/setup.sh"

cat << "EOF"
     TANK                ROCKET
   _______              /^\
  /  ___  \            / | \
 / /     \ \          /  |  \
| |  [ ]  | |        |   |   |
| |_______| |        |  [ ]  |
 \___|_|___/         |   |   |
  [_________]        |___|___|
 /o|       |o\          | |
|__|_______|__|         | |
  O         O          /   \
                       \___/
                       _| |_
EOF

cd "$DOCKER_DIR"
./setup.sh
