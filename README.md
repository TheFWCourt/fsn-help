# Family Shopping Network

Website: https://thefwcourt.github.io/fsn-help/

Home, Features, How it works, Questions, Help, What's new, Privacy and Terms, in English, Español and Français.

## How the site is built

The pages are generated. Don't edit the `.html` files by hand: edit the sources in `site/` and rebuild.

- `site/config.json`: languages, the default language, the site address, the support email, the App Store links, and the numbers the pages quote (free list limit, built-in barcodes, recipes, days before the relay removes an unchanged family).
- `site/i18n/en.json`, `es.json`, `fr.json`: every word on the site, one file per language. A key missing from Spanish or French falls back to English.
- `site/build.py`: builds every page (Python 3, standard library only).
- `site/site.css`: the one stylesheet.

```
python3 site/build.py
```

English pages go in the repository root, Spanish in `es/`, French in `fr/`. The build also writes `sitemap.xml` and `gallery.html` (the old gallery address, which now opens Features).

`scan.html` is not generated and is left as it is.

### Languages

- The first visit to an English page picks Spanish or French from the browser's language; anything else stays English.
- The selector "English · Español · Français" is on every page, and the choice is remembered on that device.
- Old links ending `#fr` or `#es` still open that language.

To add a language (for example German): copy `site/i18n/en.json` to `site/i18n/de.json`, translate it (its `meta` block holds the language's own name, `html_lang` and `og_locale`), add `"de"` to `languages` in `site/config.json`, and rebuild.

### Before a translation goes live

The Spanish and French Privacy and Terms pages show a note that the translation still needs a person to check it, and that English wins if they differ. Have someone check them, then remove `legal_note` from that language's file and rebuild.

The "Ask an AI" box on Questions sends the AI the facts in English (`questions.ask_context` in `en.json`) and asks it to answer in the page's language.

## Before the Mac release

- Put the App Store and Mac App Store addresses in `app_store_url` and `mac_app_store_url` in `site/config.json`. Until then the buttons say "Coming soon".
- Retake the screenshots in `img/` from the release build (new icon, family chat).
- Update the 1.0 entry and date in What's new (`whats-new` in each language file).
- Check the Free and Full feature lists against the release build.
- Check the numbers in `site/config.json` against the release build.
