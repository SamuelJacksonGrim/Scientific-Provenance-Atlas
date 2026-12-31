# Static website

The standard-library builder creates `_site/` (ignored by Git), with ordinary HTML pages, a machine-readable catalog, search, subject and mechanism browsing, reference links, and backlinks. The generated site is not edited by hand. All internal links are relative so the site works below the project URL.

GitHub Pages must be enabled once under Settings → Pages → Source: GitHub Actions. The main workflow will upload only validated output and deploy it. There is no scheduled rebuild. Use the workflow's Run workflow button to retry a failed deployment or initialize the site.
