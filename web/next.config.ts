import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  cacheComponents: true,
  partialPrefetching: true,
  // 引っ越しのあと、古い公開先 (Render) で MOVED_TO=https://新しい住所 を決めて公開し直すと、どのページも新しい住所へ送る。
  // 書き込みも届かなくなるので、成績が古いデータベースに入ることがない
  async redirects() {
    const to = process.env.MOVED_TO;
    return to ? [{ source: "/:path*", destination: `${to}/:path*`, permanent: false }] : [];
  },
};

export default nextConfig;
