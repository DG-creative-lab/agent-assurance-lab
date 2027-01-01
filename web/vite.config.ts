import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

const host = "127.0.0.1";
const dev = host + ":5173";
const python = "http://" + host + ":18766";

// Only forward same-origin browser posts to the disposable Rules host.
function localOnly(): Plugin {
  return {
    name: "local-workspace",
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const api = req.url?.startsWith("/api/");
        if (
          req.headers.host !== dev ||
          (api &&
            (req.method !== "POST" ||
              req.headers.origin !== "http://" + dev ||
              req.headers["content-type"]?.split(";")[0] !==
                "application/json"))
        ) {
          res.writeHead(403).end();
          return;
        }
        next();
      });
    },
  };
}

export default defineConfig({
  plugins: [localOnly(), react()],
  build: {
    manifest: true,
    rolldownOptions: {
      input: { workspace: "index.html", callback: "return.ts" },
    },
  },
  server: {
    host,
    port: 5173,
    strictPort: true,
    cors: false,
    fs: {
      allow: ["."],
      deny: [
        ".env",
        ".env.*",
        "*.{crt,pem,key}",
        "**/.git/**",
        "**/src/*.json",
      ],
    },
    proxy: {
      "^/api/": {
        target: python,
        changeOrigin: true,
        headers: { Origin: python },
      },
    },
  },
});
