FROM caddy:2-alpine
COPY . /srv
# js/config.js is git-ignored: it is written from the service variables at start.
# A missing variable stops the start, so a half-configured site is never served.
CMD : "${API_URL:?}" "${SUPABASE_URL:?}" "${SUPABASE_PUBLISHABLE_KEY:?}" "${PORT:?}" \
 && printf 'export const config = {\n  apiUrl: "%s",\n  supabaseUrl: "%s",\n  supabasePublishableKey: "%s",\n};\n' \
      "$API_URL" "$SUPABASE_URL" "$SUPABASE_PUBLISHABLE_KEY" > /srv/js/config.js \
 && exec caddy file-server --root /srv --listen ":$PORT"
