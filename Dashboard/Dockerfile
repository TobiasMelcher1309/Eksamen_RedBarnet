FROM nginx:1.27-alpine

# Docker's official Nginx entrypoint expands API_UPSTREAM in this template
# when the container starts. This keeps one image usable locally and in Azure.
ENV API_UPSTREAM=http://api:8000
ENV NGINX_RESOLVER=127.0.0.11

COPY Dashboard/static/ /usr/share/nginx/html/
COPY Dashboard/nginx.conf.template /etc/nginx/templates/default.conf.template

EXPOSE 80
