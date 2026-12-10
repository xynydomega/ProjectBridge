export default async function handler(req, res) {
  if (req.method !== "GET" && req.method !== "HEAD") {
    res.setHeader("Allow", "GET, HEAD");
    return res.status(405).send("Method not allowed.");
  }

  const backend = (process.env.BRIDGE_BACKEND_URL || "").replace(/\/+$/, "");

  if (!backend) {
    return res.status(503).send("Project data is unavailable.");
  }

  try {
    const response = await fetch(
      `${backend}/api/v1/project/hierarchy`,
      {
        headers: { Accept: "application/json" },
        cache: "no-store"
      }
    );

    if (!response.ok) {
      throw new Error(`Backend returned ${response.status}`);
    }

    const payload = await response.json();
    const data = payload?.data;
    const hierarchy = data?.hierarchy;

    if (!payload?.success || !hierarchy) {
      throw new Error("Project hierarchy is unavailable.");
    }

    function cleanName(value) {
      return String(value ?? "unnamed")
        .replace(/[\r\n\t]/g, " ")
        .trim();
    }

    function renderNode(node, prefix = "", isLast = true, isRoot = false) {
      const isDirectory = node.type === "directory";
      const name = cleanName(node.name) + (isDirectory ? "/" : "");
      const branch = isRoot ? "" : (isLast ? "??? " : "??? ");
      const lines = [`${prefix}${branch}${name}`];

      const children = Array.isArray(node.children) ? node.children : [];
      const childPrefix = isRoot
        ? ""
        : prefix + (isLast ? "    " : "?   ");

      children.forEach((child, index) => {
        lines.push(
          renderNode(
            child,
            childPrefix,
            index === children.length - 1,
            false
          )
        );
      });

      return lines.join("\n");
    }

    const projectName = cleanName(
      data.project_name || hierarchy.name || "Active project"
    );

    const output = [
      "Project Bridge",
      `Project: ${projectName}`,
      "",
      "Project Structure:",
      renderNode(hierarchy, "", true, true),
      ""
    ].join("\n");

    res.setHeader("Content-Type", "text/plain; charset=utf-8");
    res.setHeader("Cache-Control", "no-store, max-age=0");

    return res.status(200).send(req.method === "HEAD" ? "" : output);

  } catch (error) {
    console.error("Plain-text project endpoint failed:", error);
    return res.status(502).send("Could not retrieve the active project structure.");
  }
}
