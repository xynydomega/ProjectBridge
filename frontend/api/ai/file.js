export default async function handler(req, res) {
  if (req.method !== "GET") {
    res.setHeader("Allow", "GET");
    return res.status(405).json({ error: "Method not allowed." });
  }

  const backend = (process.env.BRIDGE_BACKEND_URL || "").replace(/\/+$/, "");
  if (!backend) {
    return res.status(500).json({ error: "BRIDGE_BACKEND_URL is not configured." });
  }

  const filePath = typeof req.query.path === "string" ? req.query.path : "";
  if (!filePath.trim()) {
    return res.status(400).json({ error: "Supply a file path using ?path=..." });
  }

  try {
    const target = new URL(`${backend}/api/v1/project/file`);
    target.searchParams.set("path", filePath);

    const upstream = await fetch(target, {
      headers: { Accept: "application/json" },
      cache: "no-store"
    });

    const body = await upstream.text();

    if (!upstream.ok) {
      res.setHeader(
        "Content-Type",
        upstream.headers.get("content-type") || "application/json; charset=utf-8"
      );
      return res.status(upstream.status).send(body);
    }

    let payload;
    try {
      payload = JSON.parse(body);
    } catch {
      return res.status(502).json({ error: "Backend returned invalid JSON." });
    }

    const content = payload?.data?.content;
    if (typeof content !== "string") {
      return res.status(502).json({
        error: "Backend response did not contain file content.",
        response: payload
      });
    }

    res.setHeader("Content-Type", "text/plain; charset=utf-8");
    res.setHeader("Cache-Control", "no-store");
    res.setHeader("X-Project-File", filePath);
    return res.status(200).send(content);
  } catch (error) {
    return res.status(502).json({
      error: "Could not retrieve the project file.",
      detail: String(error)
    });
  }
}
