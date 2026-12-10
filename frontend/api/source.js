export default async function handler(req, res) {
  if (req.method !== "GET") {
    res.setHeader("Allow", "GET");
    return res.status(405).send("Method not allowed.");
  }

  const backend = (process.env.BRIDGE_BACKEND_URL || "").replace(/\/+$/, "");
  if (!backend) {
    return res.status(500).send("BRIDGE_BACKEND_URL is not configured.");
  }

  const rawPath = typeof req.query.path === "string"
    ? req.query.path
    : Array.isArray(req.query.path) ? req.query.path.join("/") : "";

  if (!rawPath.trim()) {
    return res.status(400).send("A project file path is required.");
  }

  const encodedPath = rawPath.split("/").map(encodeURIComponent).join("/");

  try {
    const upstream = await fetch(`${backend}/api/v1/source/${encodedPath}`, {
      headers: {
        Accept: "text/html",
        "X-Forwarded-Host": req.headers.host || "",
        "X-Forwarded-Proto": "https"
      },
      cache: "no-store"
    });

    const body = await upstream.text();
    res.setHeader(
      "Content-Type",
      upstream.headers.get("content-type") || "text/html; charset=utf-8"
    );
    res.setHeader("Cache-Control", "no-store");
    return res.status(upstream.status).send(body);
  } catch (error) {
    return res.status(502).send(`Could not reach Project Bridge: ${String(error)}`);
  }
}
