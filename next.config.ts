import type { NextConfig } from "next";

const AGENT_URL = process.env.AGENT_URL || "http://localhost:8123";

const nextConfig: NextConfig = {
  // Proxy data fetches to the FastAPI backend so the browser stays same-origin (no CORS).
  async rewrites() {
    return [
      {
        source: "/api/data/:path*",
        destination: `${AGENT_URL}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
