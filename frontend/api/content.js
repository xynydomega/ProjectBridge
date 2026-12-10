export default async function handler(req, res) {
  if (req.method !== "GET" && req.method !== "HEAD") {
    res.setHeader("Allow", "GET, HEAD");
    return res.status(405).json({
      success: false,
      error: "Read-only endpoint. Only GET and HEAD are allowed."
    });
  }

  const backend = (process.env.BRIDGE_BACKEND_URL || "").replace(/\/+$/, "");

  if (!backend) {
    return res.status(503).json({
      success: false,
      error: "Backend URL is not configured."
    });
  }

  try {
    const upstream = await fetch(
      `${backend}/api/v1/project/hierarchy`,
      {
        method: "GET",
        headers: { Accept: "application/json" },
        cache: "no-store"
      }
    );

    const payload = await upstream.json();

    res.setHeader("Content-Type", "application/json; charset=utf-8");
    res.setHeader("Cache-Control", "no-store, max-age=0");

    if (!upstream.ok || !payload?.success) {
      return res.status(upstream.status || 502).json({
        success: false,
        error: "Could not retrieve project hierarchy."
      });
    }

    return res.status(200).json({
      success: true,
      project_name: payload.data?.project_name ?? null,
      hierarchy: payload.data?.hierarchy ?? null
    });

  } catch (error) {
    console.error("Public content API failed:", error);

    return res.status(502).json({
      success: false,
      error: "Project backend is unavailable."
    });
  }
}
