"""Read the FBI CSV distribution's PostgreSQL schema companions without executing SQL."""
import io
import re


def profiles(stream, asset, options, budget, cancelled):
    from substancenet_census_readers import CountingReader, ReaderUnavailable, check, fields_from_names

    label = asset['path']
    counter = CountingReader(stream, budget, cancelled, options.get('emit'), label)
    ident = r'[a-z_][a-z_0-9]*'
    tables, comments, keys = {}, {}, {}
    current = pending_fk = None
    foreign_keys = {}
    column_list = rf'{ident}(?:,\s*{ident})*'
    companion = False
    with io.BufferedReader(counter) as lines:
        for raw in lines:
            check(cancelled)
            line = raw.decode('utf-8').strip()
            if not line or line.startswith('--'):
                continue
            if pending_fk is not None:
                match = re.fullmatch(rf'REFERENCES public\.({ident}) \(({column_list})\)(?: ON DELETE CASCADE)?;+', line, re.I)
                if not match:
                    raise ReaderUnavailable(f'Unsupported foreign key continuation in {label}')
                table, declaration = pending_fk
                foreign_keys.setdefault(table.lower(), []).append(declaration + ' ' + line)
                pending_fk = None
                continue
            if current is not None:
                if line == ');' and tables[current]:
                    current = None
                    continue
                match = re.fullmatch(rf'({ident}) ([a-z][a-z0-9 ]*?(?:\(\d+(?:,\s*\d+)?\))?(?:\[\])?)( DEFAULT \x27[^\x27]*\x27::[a-z_0-9]+)?( NOT NULL)?,?(?:\s+--.*)?', line, re.I)
                if match and match[1].lower() not in {'constraint', 'primary', 'unique', 'foreign', 'check', 'exclude', 'like'}:
                    tables[current].append(match.groups())
                    continue
            else:
                match = re.fullmatch(rf'CREATE TABLE ({ident}) \(', line, re.I)
                if match and match[1] not in tables:
                    current = match[1]
                    tables[current] = []
                    continue
                match = re.fullmatch(rf"COMMENT ON COLUMN ({ident})\.({ident}) IS '(.*)';", line, re.I)
                if match:
                    comments[match[1], match[2]] = match[3].replace("''", "'")
                    continue
                match = re.fullmatch(rf'ALTER TABLE ONLY public\.({ident}) ADD CONSTRAINT ({ident}) PRIMARY KEY \(({ident}(?:,\s*{ident})*)\);+', line, re.I)
                if match:
                    keys[match[1].lower()] = {'name': match[2], 'columns': [s.strip() for s in match[3].split(',')]}
                    continue
                match = re.fullmatch(rf'ALTER TABLE ONLY public\.({ident}) ADD CONSTRAINT {ident} FOREIGN KEY \(({column_list})\)', line, re.I)
                if match:
                    pending_fk = (match[1], line)
                    continue
                if any(re.fullmatch(pattern, line, re.I) for pattern in (
                    r'SET [a-z_]+ = [^;]+;',
                    r'CREATE EXTENSION IF NOT EXISTS plpgsql WITH SCHEMA pg_catalog;',
                    r"COMMENT ON EXTENSION plpgsql IS '[^']*';",
                    r'(?:DROP SCHEMA public CASCADE|CREATE SCHEMA public|GRANT ALL ON SCHEMA public TO (?:postgres|public));',
                    rf'ALTER TABLE {ident} (?:ENABLE|DISABLE) TRIGGER ALL;',
                    rf"\\COPY {ident} FROM '[a-z_0-9]+\.csv' DELIMITER ',' HEADER CSV(?: encoding '[a-z0-9_-]+')?;",
                )):
                    companion = True
                    continue
            raise ReaderUnavailable(f'Unsupported FBI PostgreSQL companion syntax in {label}')
    if current is not None or pending_fk is not None or not (tables or companion):
        raise ReaderUnavailable(f'Incomplete FBI PostgreSQL companion in {label}')
    output = []
    for table, columns in tables.items():
        fields = fields_from_names([column[0] for column in columns], label)
        for field, (name, data_type, default, not_null) in zip(fields, columns):
            field['data_type'] = data_type
            field['nullable'] = not not_null
            if default:
                field['notes'] = default.strip()
            field['description'] = comments.get((table, name))
        output.append(dict(label=table, fields=fields, row_count=None, evidence_class='Recorded',
                           schema_complete=True, schema_completion_method='complete PostgreSQL table declaration',
                           native_structure={'scope': 'DDL only; observation rows are not counted here', 'primary_key': keys.get(table.lower()), 'foreign_key_declarations': foreign_keys.get(table.lower(), [])}))
    return output, counter.bytes_read
