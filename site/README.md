# Static website

The standard-library builder creates `_site/` (ignored by Git), with ordinary HTML pages, a machine-readable catalog, search with filters, a subject tree, mechanism pages, breadcrumbs, per-reference verification evidence and backlinks. Every page carries a content security policy that allows only the site's own files, so do not add inline scripts or styles. The generated site is not edited by hand. All internal links are relative so the site works below the project URL.

GitHub Pages must be enabled once under Settings → Pages → Source: GitHub Actions. The main workflow will upload only validated output and deploy it. There is no scheduled rebuild. Use the workflow's Run workflow button to retry a failed deployment or initialize the site.
