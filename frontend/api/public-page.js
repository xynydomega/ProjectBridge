export default async function handler(req, res) {
  if (req.method !== "GET" && req.method !== "HEAD") {
    res.setHeader("Allow", "GET, HEAD");
    return res.status(405).send("Method not allowed.");
  }

  const backend = (process.env.BRIDGE_BACKEND_URL || "").replace(/\/+$/, "");
  const host = req.headers["x-forwarded-host"] || req.headers.host;
  const protocol = req.headers["x-forwarded-proto"] || "https";
  const origin = `${protocol}://${host}`;

  try {
    const shellResponse = await fetch(`${origin}/index.html`, {
      cache: "no-store"
    });

    if (!shellResponse.ok) {
      throw new Error(`Could not load frontend shell: ${shellResponse.status}`);
    }

    let html = await shellResponse.text();

    let projectName = "Project data unavailable";
    let treeMarkup = "<p>The active project structure is currently unavailable.</p>";

    if (backend) {
      try {
        const upstream = await fetch(
          `${backend}/api/v1/project/hierarchy`,
          {
            headers: { Accept: "application/json" },
            cache: "no-store"
          }
        );

        if (upstream.ok) {
          const payload = await upstream.json();
          const data = payload?.data;
          const hierarchy = data?.hierarchy;

          if (payload?.success && hierarchy) {
            projectName = data.project_name || hierarchy.name || projectName;

            function escapeHtml(value) {
              return String(value).replace(/[&<>"']/g, character => ({
                "&": "&amp;",
                "<": "&lt;",
                ">": "&gt;",
                '"': "&quot;",
                "'": "&#39;"
              })[character]);
            }

            function renderNode(node) {
              const isDirectory = node.type === "directory";
              const label = escapeHtml(node.name) + (isDirectory ? "/" : "");
              const children = Array.isArray(node.children) ? node.children : [];

              return `<li><span>${label}</span>${
                children.length
                  ? `<ul>${children.map(renderNode).join("")}</ul>`
                  : ""
              }</li>`;
            }

            treeMarkup = `<ul>${renderNode(hierarchy)}</ul>`;
          }
        }
      } catch (error) {
        console.error("Project hierarchy unavailable:", error);
      }
    }

    const publicContent = `
      <main id="bridge-prerendered">
        <h1>Project Bridge</h1>
        <h2>${escapeHtml(projectName)}</h2>
        <p>A live view of the project's directory and file structure.</p>
        <section aria-label="Project file hierarchy">
          <h3>Project Structure</h3>
          ${treeMarkup}
        </section>
      </main>
    `;

    html = html.replace(
      /<title>[\s\S]*?<\/title>/i,
      `<title>${escapeHtml(projectName)} | Project Bridge</title>`
    );

    const rootPattern = /<div\s+id=["']root["']\s*>\s*<\/div>/i;

    if (!rootPattern.test(html)) {
      throw new Error("Could not find the React root element in index.html.");
    }

    html = html.replace(rootPattern, `<div id="root">${publicContent}</div>`);

    res.setHeader("Content-Type", "text/html; charset=utf-8");
    res.setHeader("Cache-Control", "no-store, max-age=0");
    return res.status(200).send(req.method === "HEAD" ? "" : html);

  } catch (error) {
    console.error("Public page generation failed:", error);
    return res.status(500).send("Could not generate the Project Bridge page.");
  }
}
