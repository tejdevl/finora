FROM node:22-bookworm-slim AS client
WORKDIR /client
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

FROM nginxinc/nginx-unprivileged:stable-alpine
COPY --from=client /client/dist/ /usr/share/nginx/html/
COPY --from=backend_assets /usr/local/lib/python3.13/site-packages/django/contrib/admin/static/ /usr/share/nginx/html/static/
COPY deploy/nginx.conf.template /etc/nginx/templates/default.conf.template
USER 101:101

