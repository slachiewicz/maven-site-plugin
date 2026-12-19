#!/usr/bin/env python3
"""Publish reviewed Maven Site Plugin drafts and issue comments with GitHub CLI. Dry run by default."""
import argparse
import json
import subprocess

REPO = "apache/maven-site-plugin"
DRAFTS = {
    "953": {
        "branch": "fix/msite-807-local-staging",
        "title": "[MSITE-807] Stage local sites with NIO and preserve internal relative links",
        "body": "Refs #953 and #1129. Opt in with -Dmaven.site.localStaging=true. Local staging bypasses Wagon. Remote deployment and default behavior stay unchanged. This is a first step towards #1129, not full transport replacement. Exercised internal, dangling, looping, escaping and absolute symlinks, repeated staging and destination traversal checks on Linux with Java 21. Maven verification and Windows coverage pending."
    },
    "1050": {
        "branch": "fix/msite-910-breadcrumb-hrefs",
        "title": "[MSITE-910] Allow selected breadcrumb links to be omitted after inheritance",
        "body": "Refs #1050. Doxia merges inherited and generated breadcrumb items before the plugin receives the model. Filter by exact effective href, leaving other ancestors intact. This also removes explicit links at the same href. The IT covers the resulting trail using explicit links. A three-level reactor test and Maven verification are pending."
    },
    "1066": {
        "branch": "fix/msite-911-attach-resources",
        "title": "[MSITE-911] Attach static site resources as an explicit ZIP artifact",
        "body": "Refs #1066. Separate producer goal and documented dependency:unpack execution for consumers. No probing unrelated ancestors. Includes an archive-content IT. Maven verification and a cross-project install/consume test remain pending."
    },
    "1140": {
        "branch": "fix/msite-1016-single-project-stage",
        "title": "[MSITE-1016] Allow local staging without a site URL for a single project",
        "body": "Refs #1140. Stage at the root when no module mapping is needed. Keep URL validation for filtered reactors, explicit topSiteURL and deployment. Four unit cases and a usage update included. Isolated Java checks passed with stand-ins for Maven types. Maven verification pending."
    },
    "1153": {
        "branch": "fix/msite-1036-shared-source",
        "title": "[MSITE-1036] Expose the shared source directory in Doxia Sitetools",
        "body": "Refs #1153. Enable with -Dmaven.site.sharedSourceDirectory=true. Doxia 2.2.0 owns extension matching and duplicate detection. Added a mixed Markdown/XDoc IT alongside a legacy Markdown directory. Maven verification pending."
    }
}
COMMENTS = {
    "953": "The proposed local NIO staging option preserves direct relative links inside the generated site and warns on dangling, absolute or escaping links. I checked the copy logic on Linux with Java 21, including repeated staging and a link back to the current directory. Maven and Windows verification remain pending.",
    "1050": "Doxia adds the parent entry during inheritance. At rendering time the plugin sees the merged trail. The proposed `excludedBreadcrumbHrefs` setting omits a specific effective href while retaining the other ancestors. An explicit link with the same href would also be omitted.",
    "1066": "Following the discussion on #1352, the proposed `attach-resources` goal packages only `src/site/resources`. Consumers explicitly unpack the selected `site-resources` ZIP in `pre-site`. A missing requested artifact fails resolution and the plugin never probes unrelated ancestors.",
    "1121": "The per-document configuration in #1346 selects by parser ID and optional file patterns. The first matching configuration wins. The tests also check that one document’s parser settings do not leak into the next.",
    "1129": "Local staging can bypass Wagon independently of remote deployment. The proposal for #953 adds that opt-in path. Removing the dependency entirely still requires a migration for remote providers, credentials, proxies and permission handling.",
    "1140": "The staging destination already defaults locally. The failure comes from calculating a module path from the deployment URL. I propose using the staging root for a single project with no site URL and keeping URL validation for multi-project builds and explicit `topSiteURL`.",
    "1153": "Doxia Sitetools 2.2.0 already implements `setSharedSourceDirectory`. The plugin can expose that switch and keep the existing format directories enabled. The proposed IT mixes Markdown and XDoc in `src/site/source` alongside `src/site/markdown`.",
    "1355": "The current head of #1346 already normalizes the platform separator to `/` for `regex:` and delegates `glob:` to the filesystem. The matcher tests cover Windows-style paths and non-matches. I also checked those cases in isolation on Java 21."
}

def gh(*args):
    return subprocess.check_output(["gh", *args], text=True).strip()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if not args.publish:
        print(json.dumps({"drafts": DRAFTS, "comments": COMMENTS}, indent=2, ensure_ascii=False))
        return
    if gh("api", "user", "--jq", ".login") != "slachiewicz":
        raise SystemExit("Select the slachiewicz GitHub CLI account first.")
    links = {}
    for number, item in DRAFTS.items():
        head = "slachiewicz:" + item["branch"]
        prior = json.loads(gh("api", f"repos/{REPO}/pulls?state=all&head={head}&base=master"))
        if prior:
            links[number] = prior[0]["html_url"]
        else:
            links[number] = gh("pr", "create", "--repo", REPO, "--draft", "--base", "master",
                               "--head", head, "--title", item["title"], "--body", item["body"])
        print(links[number])
    links["1129"] = links["953"]
    for number, body in COMMENTS.items():
        endpoint = f"repos/{REPO}/issues/{number}"
        if gh("api", endpoint, "--jq", ".state") != "open":
            continue
        if number in links:
            body += "\n\nProposal: " + links[number]
        prior = json.loads(gh("api", endpoint + "/comments", "--paginate", "--slurp"))
        if any(c["user"]["login"] == "slachiewicz" and c["body"].strip() == body for page in prior for c in page):
            continue
        print(gh("issue", "comment", number, "--repo", REPO, "--body", body))

if __name__ == "__main__":
    main()
