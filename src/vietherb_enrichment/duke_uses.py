"""Plant uses recorded in Dr. Duke's ethnobotany table for the taxa of the book sheet.

fetch-names : GBIF usages of every synonym through which a record would match (snapshot).
analyze     : offline; writes data/derived/<id>.tsv, one line per record, and
              data/profiles/<id>.json.

One record says that a printed source lists a use for a plant name. It is a report of a
use, never evidence that the plant works or is safe. Two limits, measured against one of
the cited books in tools/duke_checks_20261228:
- the use itself was found in the book for all 30 sampled records;
- COUNTRY is not the place of use. It is often the region the book covers, and sometimes a
  language. It is kept as region_as_recorded and must not be shown as a place of use.

A record is matched by species name. Without its author a synonym can belong to several
species, so each match says what it rests on:
    sheetName    the record has the name used in the sheet
    synonym      GBIF has the synonym for this species only
    sharedName   GBIF has it for another species (too): a person must decide
    unchecked    GBIF has not settled the name or the species of the row
"""
import argparse
import collections
import csv
import io
import json
import re
import urllib.parse
import zipfile
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from .acquire import _hashes
from .gbif_taxa import BACKBONE, fetch, load_responses

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'data/manifests/duke-ethnobotany-2016.json'
TAXA = ROOT / 'data/derived/gbif-pilot-20261220.tsv'
SYNONYMS = ROOT / 'data/annotation/pilot-synonyms-20261228.tsv'
NAMES_SNAPSHOT = 'gbif-duke-names-20261228'
FIRST_RANKS = {'A': 48, 'B': 32}    # the pilot if the book had every plant of the first ranks
BASES = ('sheetName', 'synonym', 'sharedName', 'unchecked')
UNSPECIFIED = ('', 'Elsewhere', 'Elseewhere')
LANGUAGES = ('Arabic', 'Chinese', 'Danish', 'Dutch', 'English', 'French', 'German', 'Italian',
             'Portuguese', 'Sanscrit', 'Spanish', 'Swedish', 'Ukrainian')
COLUMNS = ('row', 'qid', 'organism_name', 'duke_taxon', 'name_basis', 'use',
           'region_as_recorded', 'reference_code', 'reference_status', 'ethno_id')


def species_name(text):
    """'genus epithet' in lower case; '' when the text does not name one species."""
    words = [w for w in (text or '').replace('×', ' ').split() if w.lower() != 'x']
    if len(words) < 2 or words[1] == 'spp' or not re.fullmatch('[a-z][a-z-]{2,}', words[1]):
        return ''
    return f'{words[0]} {words[1]}'.lower()


def _spelling(code):
    return re.sub(r'[\s.,;:]', '', code)     # keeps the case: Nas is not NAS


def reference_index(rows):
    """{code without spaces and punctuation: long form} of the REFERENCES table."""
    out = {}
    for r in rows:
        if out.setdefault(_spelling(r['REFERENCE']), r['LONGREF'].strip()) != r['LONGREF'].strip():
            out[_spelling(r['REFERENCE'])] = ''        # one code, two works
    return {k: v for k, v in out.items() if k and v}


def resolve_reference(code, index):
    """(status, long form) of an abbreviated reference.

    listed          in the source's own reference table
    woiVolume       Woi.<n>: volume n of The Wealth of India (the genera follow its volumes)
    economicBotany  Eb<volume>: <page>, checked on Crossref for volumes 24, 28, 30 and 33
    unresolved / empty
    """
    code = (code or '').strip()
    if not code:
        return 'empty', ''
    if _spelling(code) in index:
        return 'listed', index[_spelling(code)]
    if m := re.fullmatch(r'Woi\.([1-9]|1[01])', code):
        return 'woiVolume', f"{index['WOI']} Volume {m[1]}." if 'WOI' in index else ''
    if m := re.fullmatch(r'E[bB]\s?(\d\d)\s?:\s?(\d{1,3})', code):
        return 'economicBotany', f'Economic Botany {m[1]}, page {m[2]}.'
    return 'unresolved', ''


def region_kind(region):
    region = (region or '').strip()
    return ('unspecified' if region in UNSPECIFIED else
            'language' if region in LANGUAGES else 'place')


def names_by_row(taxa, synonym_rows):
    """{qid: (name in the sheet, set of its synonyms)}."""
    synonyms = {r['qid']: {species_name(n) for n in r['other_names'].split(';')}
                for r in synonym_rows}
    if set(synonyms) != {t['qid'] for t in taxa}:
        raise IntegrityError('Synonym table was made for another set of taxa')
    return {t['qid']: (species_name(t['organism_name']),
                       synonyms[t['qid']] - {species_name(t['organism_name']), ''}) for t in taxa}


def by_species(records):
    out = collections.defaultdict(list)
    for r in records:
        out[species_name(r['TAXON'])].append(r)
    out.pop('', None)
    return out


def synonyms_to_check(names, recorded):
    return sorted({n for _, synonyms in names.values() for n in synonyms if n in recorded})


def _response_file(name):
    return f"name-{name.replace(' ', '-')}.json"


def request_plan(names):
    query = '/species?' + urllib.parse.urlencode({'datasetKey': BACKBONE, 'limit': 100})
    return [('backbone-dataset.json', f'/dataset/{BACKBONE}')] + [
        (_response_file(n), f"{query}&name={urllib.parse.quote(n.capitalize())}") for n in names]


def species_with_name(response):
    """Keys of the plant species that GBIF calls by this name; doubtful names are ignored."""
    if not response['endOfRecords']:
        raise IntegrityError('More name usages than one page')
    return {str(u['speciesKey']) for u in response['results']
            if u.get('kingdom') == 'Plantae' and u.get('rank') == 'SPECIES'
            and u.get('taxonomicStatus') != 'DOUBTFUL' and u.get('speciesKey')}


def synonym_basis(resolved_key, keys):
    if not resolved_key or not keys:
        return 'unchecked'
    return 'synonym' if keys == {resolved_key} else 'sharedName'


def match(taxa, names, recorded, keys_of_name, references):
    """One line per (row of the sheet, record), ordered like the sheet."""
    out = []
    for t in taxa:
        own, synonyms = names[t['qid']]
        found = [(own, 'sheetName')] + [
            (n, synonym_basis(t['resolved_key'], keys_of_name[n]))
            for n in sorted(synonyms) if n in recorded]
        for name, basis in found:
            for r in recorded.get(name, ()):
                out.append(dict(zip(COLUMNS, (
                    f"{t['pool']}-{t['rank']}", t['qid'], t['organism_name'], r['TAXON'].strip(),
                    basis, r['ACTIVITY'].strip(), r['COUNTRY'].strip(), r['REFERENCE'].strip(),
                    resolve_reference(r['REFERENCE'], references)[0], int(r['ETHNO'])))))
    return out


def summarize(lines, taxa):
    """Counts for the given rows of the sheet. 'pairs' are distinct (row, use) pairs."""
    rows = {f"{t['pool']}-{t['rank']}" for t in taxa}
    lines = [x for x in lines if x['row'] in rows]
    safe = [x for x in lines if x['name_basis'] in ('sheetName', 'synonym')]

    def size(part):
        uses, sources = collections.defaultdict(set), collections.defaultdict(set)
        for x in part:
            uses[x['row']].add(x['use'])
            sources[x['row'], x['use']].add(x['reference_code'])
        return {'taxa': len(uses), 'taxaWith5Uses': sum(len(u) >= 5 for u in uses.values()),
                'records': len(part), 'pairs': len(sources),
                'pairsWith2References': sum(len(s) > 1 for s in sources.values())}
    count = lambda part, key: dict(sorted(collections.Counter(map(key, part)).items()))  # noqa: E731
    return {'rowsOfSheet': len(rows),
            'sheetNameOnly': size([x for x in lines if x['name_basis'] == 'sheetName']),
            'withUnsharedSynonyms': size(safe),
            'withEveryName': size(lines),
            'recordsByNameBasis': {b: sum(x['name_basis'] == b for x in lines) for b in BASES},
            'recordsByReferenceStatus': count(safe, lambda x: x['reference_status']),
            'recordsByRegionKind': count(safe, lambda x: region_kind(x['region_as_recorded']))}


# --- input and command line --------------------------------------------------

def read_source(manifest_path=SOURCE, root=ROOT):
    """(ethnobotany records, reference rows) from the archive, checked against its manifest."""
    manifest = json.loads(Path(manifest_path).read_text(encoding='utf-8'))
    entry = next(f for f in manifest['files'] if f['name'].endswith('.zip'))
    path = Path(root) / entry['rawPath']
    if _hashes(path)['sha256'] != entry['sha256']:
        raise IntegrityError('Archive does not match its manifest')
    with zipfile.ZipFile(path) as archive:
        return tuple(list(csv.DictReader(io.StringIO(archive.read(name).decode('utf-8'), newline='')))
                     for name in ('ETHNOBOT.csv', 'REFERENCES.csv'))


def _tsv(path, encoding='utf-8'):
    with open(path, encoding=encoding, newline='') as fh:
        return list(csv.DictReader(fh, delimiter='\t'))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('fetch-names', 'analyze'))
    parser.add_argument('--names', default=NAMES_SNAPSHOT, metavar='SNAPSHOT')
    parser.add_argument('--out', default='duke-uses-20261228')
    args = parser.parse_args(argv)
    if not all(re.fullmatch(r'[a-z0-9-]+', x) for x in (args.names, args.out)):
        raise IntegrityError('Snapshot id must be lowercase letters, digits and dashes')
    taxa = _tsv(TAXA)
    names = names_by_row(taxa, _tsv(SYNONYMS, 'utf-8-sig'))
    records, reference_rows = read_source()
    recorded = by_species(records)
    inputs = {p.name: _hashes(p)['sha256'] for p in (SOURCE, TAXA, SYNONYMS)}
    wanted = synonyms_to_check(names, recorded)
    if args.command == 'fetch-names':
        m = fetch(args.names, request_plan(wanted), input_info=inputs)
        print(json.dumps({'snapshot': m['snapshot'], 'names': len(wanted)}))
        return
    manifest_path = ROOT / 'data/manifests' / f'{args.names}.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest['input'] != inputs:
        raise IntegrityError('Names were fetched for other input files')
    responses = load_responses(manifest)
    keys = {n: species_with_name(responses[_response_file(n)]) for n in wanted}
    lines = match(taxa, names, recorded, keys, reference_index(reference_rows))
    first = [t for t in taxa if int(t['rank']) <= FIRST_RANKS[t['pool']]]
    profile = {'inputs': {**inputs, manifest_path.name: _hashes(manifest_path)['sha256']},
               'recordsInSource': len(records),
               'allRows': summarize(lines, taxa), 'firstRanks': summarize(lines, first),
               'poolA': summarize(lines, [t for t in taxa if t['pool'] == 'A']),
               'poolB': summarize(lines, [t for t in taxa if t['pool'] == 'B'])}
    with open(ROOT / 'data/derived' / f'{args.out}.tsv', 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(lines)
    (ROOT / 'data/profiles' / f'{args.out}.json').write_text(
        json.dumps(profile, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({k: profile[k] for k in ('allRows', 'firstRanks')}, indent=2))


if __name__ == '__main__':
    main()
