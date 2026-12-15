FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json .
RUN --mount=type=secret,id=ca if [ -f /run/secrets/ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/ca; fi; npm ci --no-audit
COPY . .
ARG APP
RUN npx vue-tsc --noEmit && npx vite build --base=/${APP}/
RUN mkdir -p dist/developer && cp node_modules/swagger-ui-dist/swagger-ui-bundle.js node_modules/swagger-ui-dist/swagger-ui.css dist/developer/
FROM nginx:1.28-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
