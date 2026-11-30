#!/usr/bin/env bash
# Smoke checks for a deployed environment. Usage: deploy/smoke.sh <frontend-url> <backend-url>
set -u
FRONT="${1:?frontend url}"; FRONT="${FRONT%/}"
BACK="${2:?backend url}"; BACK="${BACK%/}"
failed=0
check() { # check <description> <command...>
  if "${@:2}" >/dev/null 2>&1; then echo "ok    $1"; else echo "FAIL  $1"; failed=1; fi
}
status() { curl -s -o /dev/null -m 20 -w '%{http_code}' "$@"; }
is() { [ "$(status "${@:2}")" = "$1" ]; }
preflight() { # prints the origin the API allows for a preflight from $1
  curl -s -m 20 -o /dev/null -D - -X OPTIONS "$BACK/v1/projects" -H "Origin: $1" \
    -H "Access-Control-Request-Method: GET" -H "Access-Control-Request-Headers: authorization" |
    tr -d '\r' | awk 'tolower($1)=="access-control-allow-origin:"{print $2}'
}

config="$(curl -s -m 20 "$FRONT/js/config.js")"

check "backend /health is ok"                 sh -c "curl -s -m 20 '$BACK/health' | grep -q '\"status\":\"ok\"'"
check "frontend / answers 200"                is 200 "$FRONT/"
check "config.js points at this backend"      grep -qF "apiUrl: \"$BACK\"" <<<"$config"
check "config.js has a publishable key"       grep -qE 'supabasePublishableKey: "[^"]{20,}"' <<<"$config"
# The fetched file is only ever passed on stdin, never pasted into a command.
check "config.js holds no secret key"         sh -c 'c=$(cat); [ -n "$c" ] && ! printf %s "$c" | grep -qE "sb_secret_|service_role|\"sk-"' <<<"$config"
check "API allows the frontend origin"        [ "$(preflight "$FRONT")" = "$FRONT" ]
check "API refuses a foreign origin"          [ -z "$(preflight https://evil.example)" ]
check "API without a token answers 401"       is 401 "$BACK/v1/projects"
for path in Dockerfile .dockerignore package.json package-lock.json tests/plan.test.js node_modules/; do
  check "frontend does not serve /$path"      is 404 "$FRONT/$path"
done
exit "$failed"
