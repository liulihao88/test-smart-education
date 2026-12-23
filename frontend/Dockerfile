FROM node:22-alpine AS build
WORKDIR /web
COPY package*.json ./
RUN npm ci
COPY . .
ARG VITE_API_BASE_URL=/api/v1
ARG VITE_ENABLE_QUICK_LOGIN=false
ARG VITE_MODE=production
RUN if [ "$VITE_MODE" = development ]; then NODE_ENV=development npm run build -- --mode development; else npm run build; fi
FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web/dist /usr/share/nginx/html
