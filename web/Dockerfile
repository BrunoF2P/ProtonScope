FROM oven/bun:1.2.18-alpine

WORKDIR /app

COPY package.json ./
RUN bun install

COPY . .
RUN bun run build

EXPOSE 3000
CMD ["bun", "run", "start", "--", "-p", "3000"]
