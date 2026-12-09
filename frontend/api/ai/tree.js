export default async function handler(req, res) {
  if (req.method !== "GET") {
    res.setHeader("Allow", "GET");
    return res.status(405).json({ error: "Method not allowed." });
  }

  const backend = (process.env.BRIDGE_BACKEND_URL || "").replace(/\/+$/, "");
  if (!backend) {
    return res.status(500).json({ error: "BRIDGE_BACKEND_URL is not configured." });
  }

  try {
    const upstream = await fetch(`${backend}/api/v1/project/hierarchy`, {
      headers: { Accept: "application/json" },
      cache: "no-store"
    });

    const body = await upstream.text();
    res.setHeader(
      "Content-Type",
      upstream.headers.get("content-type") || "application/json; charset=utf-8"
    );
    res.setHeader("Cache-Control", "no-store");
    return res.status(upstream.status).send(body);
  } catch (error) {
    return res.status(502).json({
      error: "Could not reach the Project Bridge backend.",
      detail: String(error)
    });
  }
}
