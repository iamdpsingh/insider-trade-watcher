# Import SEC Form 4 XML

Use this workflow to normalize an original Form 4 obtained from EDGAR or from an operator-owned archive. The importer is local and has no subscription or API key requirement. Use the primary XML, rather than the stylesheet-rendered HTML. Keep the original bytes and the filing index or other evidence for the supplied timestamps.

For a synthetic run, execute:

```sh
uv sync --locked
uv run --locked python -m insider_trade_watcher.form4   --xml examples/form4/original.xml --metadata examples/form4/metadata.json > form4-import.json
```

The output records are ready for the existing research engine. In your request JSON, set `records` to the concatenated `records` arrays of your reviewed imports, fill in `dataset_id`, query cutoff `as_of` and `options.currency`, and run the existing `insider-trade-watcher run` command. Use the example request and policy for field shapes. The policy must explicitly permit each source ID and its rights label. Deduplicate input by accession before assembly. If different bytes share an accession, stop and resolve the conflict. A single filing will not meet the ordinary multi-officer cluster threshold.

Use publication evidence from the official filing and the UTC time when your source was actually acquired. The importer cannot infer or verify those assertions from XML. It rejects reversed or future capture times, sets archive-publication proof to false and never backdates capture. Preserve the receipt and verify its XML SHA-256 before reuse. Mark project fixtures synthetic. For actual filings use the licensed label only after reviewing your rights and intended use. The label does not imply a paid license.

Confirm the issuer CIK, exact common equity title and transaction currency against the filing and supporting metadata. The XML does not reliably establish currency. Only single-officer nonderivative code P acquisitions of that reviewed title are emitted. SEC code P covers open-market and private purchases, so market remains unknown. Set `include_private_or_unknown` to false for strictly verified open-market research. Footnote references must resolve. Read the source footnotes to interpret weighted averages, indirect ownership and special terms. This parser does not infer those terms.

Any Form 4/A is rejected for manual amendment reconciliation. If an amendment is known to exist, quarantine its original filing in the analysis set until the correction is reviewed. Row ordinals identify entries within one accession and do not match revised filings. Joint-owner rows and other security titles are excluded with reasons. Derivative rows are counted separately. Ambiguous fields, missing prices and XML with a DTD are rejected. An empty import is not proof that no reportable transactions occurred.

See the [SEC Form 4](https://www.sec.gov/files/form4.pdf), [SEC XML specification](https://www.sec.gov/files/info/edgar/ownershipxmltechspec-v3.pdf) and [SEC transaction codes](https://www.sec.gov/edgar/searchedgar/ownershipformcodes.html).

Run `uv run --locked pytest tests/test_form4.py` for the two-filing cluster and negative cases. The current evidence uses synthetic inputs. Automated EDGAR acquisition, a live filing corpus and amendment linkage remain open.
