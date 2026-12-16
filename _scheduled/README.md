# Scheduling a blog post

Posts in this folder wait here, unpublished, until their date and time. Every 15 minutes
GitHub publishes any post whose time has arrived (Houston time; 5 AM when no time is set): it builds the post page, puts it at the top of the
blog page, adds it to the sitemap and moves the file into `published/`. Nothing in this folder is visible on the site.

## Weekly steps

1. **Upload the cover image.** On GitHub, open `images/blog/`, click **Add file → Upload files**, drop the image in
   (a JPG under ~500 KB, about 1400 px wide) and commit to `main`.
2. **Create the post file.** Open `_scheduled/`, click **Add file → Create new file**, and name it like
   `2026-12-24-short-name.md`. Copy everything from `_TEMPLATE.md` into it and fill in the header:
   `title`, `date` (the day it should go live), `time` (like `1:30 pm`), `cover` (the image path from step 1), `cover_alt`,
   and `seo_title` if the title is over 43 characters. Paste the post below the second `---` line.
3. **Commit to `main`.** GitHub checks the file within a minute (Actions tab). A red ✗ means something needs fixing;
   open the run to see what, in plain English. A green ✓ means it is queued.
4. **That's it.** At that time (give or take 15 minutes), the post goes live by itself. To change a scheduled post, edit its file before the date.

To publish right away: set `date` to today, commit, and it goes live within a couple of minutes.
To publish everything due without waiting for the next run: **Actions → Publish scheduled blog posts → Run workflow**.
To unschedule: delete the file from `_scheduled/`.

## Formatting the post

The post is written in Markdown: a blank line between paragraphs, `## Heading` for section headings,
`**bold**`, `*italic*`, `- ` for bullet lists, `[link text](https://...)` for links. Plain HTML also works.

## For Claude

Claude can do all of the above: give it the approved post text, the cover image and the date, and ask it to
schedule the post. It adds the image and the file in a pull request; merging the pull request queues the post.

## Preview before the date

With Python and `pip install markdown`: `python _tools/publish_scheduled.py --preview _scheduled/FILE.md`
writes the page to `_preview/` (ignored by git). `--check` validates every queued post without publishing.
