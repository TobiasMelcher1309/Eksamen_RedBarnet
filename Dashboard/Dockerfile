FROM nginx:1.27-alpine

# Nginx udfylder API_UPSTREAM ved opstart, så samme image virker lokalt og i Azure.
ENV API_UPSTREAM=http://api:8000
ENV NGINX_RESOLVER=127.0.0.11

COPY Dashboard/static/ /usr/share/nginx/html/
COPY Dashboard/nginx.conf.template /etc/nginx/templates/default.conf.template

EXPOSE 80
