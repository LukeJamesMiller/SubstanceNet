import csv
from datetime import date
import io
from pathlib import Path
import sys
import tempfile
import unittest
import warnings
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "adapters"))
import source_pipeline as adapter

try:
    import pyarrow as arrow
    import pyarrow.parquet as parquet
except ImportError:
    arrow = parquet = None


class ParserFixture:
    """The collector's native columns and observed modern/legacy schema contract."""
    MEMBER = "NIBRS_SUSPECTED_DRUG.csv"
    README = "README.md"
    VARIABLE = "est_drug_qty"
    PUBLISHED_DATE = "incident_date_as_published"
    NATIVE = ("data_year", "suspected_drug_type_id", "property_id", "est_drug_qty",
              "drug_measure_type_id", "nibrs_suspected_drug_id")
    EXTRA = ("geo_type", "geo_code", "geo_vintage", "period_start", "period_end", "variable",
             "value_as_published", "value", "value_flag", "source_release", "suspected_drug_code",
             "suspected_drug_name", "drug_measure_code", "drug_measure_name", "incident_id",
             "agency_id", "report_date_flag")
    REQUIRED_CONTEXT = {
        "NIBRS_PROPERTY.csv": ("data_year", "property_id", "incident_id"),
        "NIBRS_incident.csv": ("data_year", "incident_id", "agency_id", "incident_date", "report_date_flag"),
        "agencies.csv": ("data_year", "agency_id", "ori", "state_postal_abbr"),
        "NIBRS_SUSPECTED_DRUG_TYPE.csv": ("suspected_drug_type_id", "suspected_drug_code", "suspected_drug_name"),
        "NIBRS_DRUG_MEASURE_TYPE.csv": ("drug_measure_type_id", "drug_measure_code", "drug_measure_name"),
    }
    LEGACY_HEADERS = {
        MEMBER: tuple(field.upper() for field in NATIVE),
        "NIBRS_PROPERTY.csv": tuple("DATA_YEAR PROPERTY_ID INCIDENT_ID PROP_LOSS_ID STOLEN_COUNT RECOVERED_COUNT".split()),
        "NIBRS_incident.csv": tuple((
            "DATA_YEAR AGENCY_ID INCIDENT_ID NIBRS_MONTH_ID CARGO_THEFT_FLAG SUBMISSION_DATE "
            "INCIDENT_DATE REPORT_DATE_FLAG INCIDENT_HOUR CLEARED_EXCEPT_ID CLEARED_EXCEPT_DATE "
            "INCIDENT_STATUS DATA_HOME ORIG_FORMAT DID").split()),
        "agencies.csv": tuple((
            "YEARLY_AGENCY_ID AGENCY_ID DATA_YEAR ORI LEGACY_ORI COVERED_BY_LEGACY_ORI "
            "DIRECT_CONTRIBUTOR_FLAG DORMANT_FLAG DORMANT_YEAR REPORTING_TYPE UCR_AGENCY_NAME "
            "NCIC_AGENCY_NAME PUB_AGENCY_NAME PUB_AGENCY_UNIT AGENCY_STATUS STATE_ID STATE_NAME "
            "STATE_ABBR STATE_POSTAL_ABBR DIVISION_CODE DIVISION_NAME REGION_CODE REGION_NAME "
            "REGION_DESC AGENCY_TYPE_NAME POPULATION SUBMITTING_AGENCY_ID SAI SUBMITTING_AGENCY_NAME "
            "SUBURBAN_AREA_FLAG POPULATION_GROUP_ID POPULATION_GROUP_CODE POPULATION_GROUP_DESC "
            "PARENT_POP_GROUP_CODE PARENT_POP_GROUP_DESC MIP_FLAG POP_SORT_ORDER SUMMARY_RAPE_DEF "
            "PE_REPORTED_FLAG MALE_OFFICER MALE_CIVILIAN PED.MALE_OFFICER+PED.MALE_CIVILIAN "
            "FEMALE_OFFICER FEMALE_CIVILIAN PED.FEMALE_CIVILIAN+PED.FEMALE_OFFICER 0 0 "
            "NIBRS_CERT_DATE NIBRS_START_DATE NIBRS_LEOKA_START_DATE NIBRS_CT_START_DATE "
            "NIBRS_MULTI_BIAS_START_DATE NIBRS_OFF_ETH_START_DATE COVERED_FLAG COUNTY_NAME MSA_NAME "
            "PUBLISHABLE_FLAG PARTICIPATED NIBRS_PARTICIPATED").split()),
        "NIBRS_SUSPECTED_DRUG_TYPE.csv": ("SUSPECTED_DRUG_TYPE_ID", "SUSPECTED_DRUG_CODE", "SUSPECTED_DRUG_NAME"),
        "NIBRS_DRUG_MEASURE_TYPE.csv": ("DRUG_MEASURE_TYPE_ID", "DRUG_MEASURE_CODE", "DRUG_MEASURE_NAME"),
    }

    @classmethod
    def legacy_layout(cls, archive, members):
        with archive.open(members[cls.MEMBER]) as stream:
            fields = tuple(next(csv.reader(io.TextIOWrapper(stream, encoding="utf-8-sig", newline=""))))
        assert fields in (cls.NATIVE, cls.LEGACY_HEADERS[cls.MEMBER])
        return fields == cls.LEGACY_HEADERS[cls.MEMBER]

    @staticmethod
    def incident_period(published_date, data_year, *, legacy):
        if legacy:
            day, month, suffix = published_date.split("-")
            assert data_year.endswith(suffix)
            months = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
            return date(int(data_year), months.index(month) + 1, int(day)).isoformat()
        assert date.fromisoformat(published_date).isoformat() == published_date
        return published_date


@unittest.skipUnless(arrow is not None, "PyArrow required")
class FBIContextTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.base = Path(self.temporary.name)
        self.output = self.base / "derived"
        self.output.mkdir()
        self.original = self.base / "fixture.zip"
        self.parser = ParserFixture
        self.tables = {
            self.parser.MEMBER: [dict(zip(self.parser.NATIVE, ("2018", "t1", "p1", "1.000", "u1", "d1")))],
            "NIBRS_PROPERTY.csv": [dict(data_year="2018", property_id="p1", incident_id="i1")],
            "NIBRS_incident.csv": [dict(data_year="2018", incident_id="i1", agency_id="a1",
                                        incident_date="2018-02-03", report_date_flag="R")],
            "agencies.csv": [dict(data_year="2018", agency_id="a1", ori="KY0010000", state_postal_abbr="KY")],
            "NIBRS_SUSPECTED_DRUG_TYPE.csv": [dict(suspected_drug_type_id="t1", suspected_drug_code="A",
                                                  suspected_drug_name="Native substance label")],
            "NIBRS_DRUG_MEASURE_TYPE.csv": [dict(drug_measure_type_id="u1", drug_measure_code="XX",
                                                 drug_measure_name="Not Reported")],
        }

    def tearDown(self):
        self.temporary.cleanup()

    def csv_bytes(self, member, *, legacy=False):
        fields = self.parser.LEGACY_HEADERS[member] if legacy else (
            self.parser.NATIVE if member == self.parser.MEMBER else self.parser.REQUIRED_CONTEXT[member])
        stream = io.StringIO(newline="")
        writer = csv.writer(stream, lineterminator="\r\n")
        writer.writerow(fields)
        for row in self.tables[member]:
            writer.writerow([row.get(field.lower() if legacy else field, "") for field in fields])
        return stream.getvalue().encode("utf-8")

    def archive(self, *, prefix="KY", legacy=False, omitted=(), renamed=None, extras=()):
        renamed = renamed or {}
        with warnings.catch_warnings(), zipfile.ZipFile(self.original, "w") as archive:
            warnings.simplefilter("ignore", UserWarning)
            for member in self.tables:
                if member not in omitted:
                    path = str(Path(prefix) / renamed.get(member, member))
                    archive.writestr(path, self.csv_bytes(member, legacy=legacy))
            for path, data in extras:
                archive.writestr(path, data)

    def derive(self, *, state="KY"):
        checks = adapter.derive_fbi(self.parser, self.original, {"sha256": "fixture"}, state, "2018",
                                    self.output, arrow, parquet)
        rows = []
        for path in checks["outputs"]:
            rows.extend(parquet.read_table(self.output / path).to_pylist())
        return checks, rows

    def assert_native_preserved(self, rows):
        self.assertEqual([{field: row[field] for field in self.parser.NATIVE} for row in rows],
                         self.tables[self.parser.MEMBER])
        self.assertEqual([row["source_record_number"] for row in rows], [str(i + 1) for i in range(len(rows))])

    def test_complete_rows_keep_native_values_zero_missing_and_unreported_units(self):
        first = self.tables[self.parser.MEMBER][0]
        self.tables[self.parser.MEMBER] += [dict(first, est_drug_qty="0", nibrs_suspected_drug_id="d2"),
                                           dict(first, est_drug_qty="", nibrs_suspected_drug_id="d3")]
        self.archive()
        checks, rows = self.derive()
        self.assert_native_preserved(rows)
        self.assertEqual(checks["records"], 3)
        self.assertEqual(checks["quantity_flags"], {"observed": 2, "missing_in_source": 1})
        self.assertEqual([row["value"] for row in rows], ["1.000", "0", ""])
        self.assertTrue(all(row["drug_measure_name"] == "Not Reported" for row in rows))
        self.assertTrue(all(row["geo_code"] == "KY0010000" and row["period_start"] == "2018-02-03" for row in rows))
        self.assertEqual(rows[0][self.parser.PUBLISHED_DATE], "2018-02-03")

    def test_confirmed_ky_nd_ne_2018_packages_do_not_require_readme(self):
        self.tables["NIBRS_incident.csv"][0]["incident_date"] = "03-FEB-18"
        for state, prefix in (("KY", "KY"), ("ND", "ND"), ("NE", "NE-2018")):
            with self.subTest(state=state):
                self.tables["agencies.csv"][0].update(ori=state + "0010000", state_postal_abbr=state)
                self.archive(prefix=prefix, legacy=True)
                checks, rows = self.derive(state=state)
                self.assert_native_preserved(rows)
                self.assertEqual(checks["member_flags"][self.parser.README], "missing_member_in_package")
                self.assertEqual(checks["selected_package"], prefix)
                self.assertEqual(rows[0]["period_start"], "2018-02-03")
                self.assertEqual(rows[0][self.parser.PUBLISHED_DATE], "03-FEB-18")

    def test_filename_case_does_not_change_legacy_header_validation(self):
        self.tables["NIBRS_incident.csv"][0]["incident_date"] = "03-FEB-18"
        renamed = {member: member.upper() for member in self.tables}
        self.archive(legacy=True, renamed=renamed)
        checks, rows = self.derive()
        self.assert_native_preserved(rows)
        self.assertEqual(checks["member_paths"]["agencies.csv"], "KY/AGENCIES.CSV")
        self.assertEqual(rows[0]["agency_context_flag"], "resolved")

    def test_missing_property_preserves_observation_and_independent_lookups(self):
        self.tables["NIBRS_PROPERTY.csv"] = []
        self.archive()
        checks, rows = self.derive()
        self.assert_native_preserved(rows)
        self.assertEqual(rows[0]["property_context_flag"], "missing_in_source")
        self.assertEqual(rows[0]["incident_context_flag"], "unresolved_upstream_context")
        for field in ("incident_id", "agency_id", "geo_code", "period_start"):
            self.assertIsNone(rows[0][field])
        self.assertEqual(rows[0]["drug_measure_name"], "Not Reported")
        self.assertEqual(checks["context_index_counts"]["NIBRS_PROPERTY.csv"]["missing_keys"], 1)

    def test_missing_incident_table_keeps_the_published_incident_reference(self):
        self.archive(omitted=("NIBRS_incident.csv",))
        checks, rows = self.derive()
        self.assert_native_preserved(rows)
        self.assertEqual(rows[0]["incident_id"], "i1")
        self.assertEqual(rows[0]["incident_context_flag"], "missing_member_in_package")
        self.assertIsNone(rows[0]["agency_id"])
        self.assertIsNone(checks["member_paths"]["NIBRS_incident.csv"])

    def test_missing_agency_keeps_incident_date_and_agency_reference(self):
        self.tables["agencies.csv"] = []
        self.archive()
        _, rows = self.derive()
        self.assert_native_preserved(rows)
        self.assertEqual(rows[0]["agency_id"], "a1")
        self.assertEqual(rows[0]["period_start"], "2018-02-03")
        self.assertEqual(rows[0]["agency_context_flag"], "missing_in_source")
        self.assertIsNone(rows[0]["geo_code"])

    def test_duplicate_context_keys_never_choose_a_row_or_multiply_drug_rows(self):
        for member, flag, field in (("NIBRS_PROPERTY.csv", "property_context_flag", "incident_id"),
                                    ("NIBRS_incident.csv", "incident_context_flag", "agency_id"),
                                    ("agencies.csv", "agency_context_flag", "geo_code"),
                                    ("NIBRS_SUSPECTED_DRUG_TYPE.csv", "drug_type_context_flag", "suspected_drug_code"),
                                    ("NIBRS_DRUG_MEASURE_TYPE.csv", "drug_measure_context_flag", "drug_measure_code")):
            with self.subTest(member=member):
                self.tables[member].append(dict(self.tables[member][0]))
                self.archive()
                checks, rows = self.derive()
                self.assert_native_preserved(rows)
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0][flag], "ambiguous_in_source")
                self.assertIsNone(rows[0][field])
                self.assertEqual(checks["context_index_counts"][member]["ambiguous_keys"], 1)
                self.tables[member].pop()

    def test_conflicting_duplicate_context_values_are_not_selected(self):
        self.tables["agencies.csv"].append(dict(self.tables["agencies.csv"][0], ori="KY9999999"))
        self.archive()
        _, rows = self.derive()
        self.assert_native_preserved(rows)
        self.assertEqual(rows[0]["agency_context_flag"], "ambiguous_in_source")
        self.assertIsNone(rows[0]["geo_code"])

    def test_blank_references_never_join_to_blank_context_keys(self):
        self.tables[self.parser.MEMBER][0].update(property_id="", drug_measure_type_id="")
        self.tables["NIBRS_PROPERTY.csv"][0]["property_id"] = ""
        self.tables["NIBRS_DRUG_MEASURE_TYPE.csv"][0]["drug_measure_type_id"] = ""
        self.archive()
        _, rows = self.derive()
        self.assert_native_preserved(rows)
        self.assertEqual(rows[0]["value"], "1.000")
        self.assertEqual(rows[0]["property_context_flag"], "blank_key_in_source")
        self.assertEqual(rows[0]["drug_measure_context_flag"], "blank_key_in_source")
        self.assertIsNone(rows[0]["incident_id"])
        self.assertIsNone(rows[0]["drug_measure_name"])

    def test_duplicate_and_blank_native_ids_retain_each_source_record(self):
        first = self.tables[self.parser.MEMBER][0]
        self.tables[self.parser.MEMBER] += [dict(first, est_drug_qty="2.000"), dict(first, nibrs_suspected_drug_id="")]
        self.archive()
        _, rows = self.derive()
        self.assert_native_preserved(rows)
        self.assertEqual([row["drug_record_key_flag"] for row in rows],
                         ["ambiguous_in_source", "ambiguous_in_source", "blank_key_in_source"])

    def test_ambiguous_member_is_flagged_without_using_another_package(self):
        member = "NIBRS_PROPERTY.csv"
        self.archive(extras=(("KY/nibrs_property.csv", self.csv_bytes(member)),))
        _, rows = self.derive()
        self.assertEqual(rows[0]["property_context_flag"], "ambiguous_member_in_package")
        self.assertIsNone(rows[0]["incident_id"])
        self.archive(omitted=(member,), extras=(("OTHER/NIBRS_PROPERTY.csv", self.csv_bytes(member)),))
        _, rows = self.derive()
        self.assertEqual(rows[0]["property_context_flag"], "missing_member_in_package")
        self.assertIsNone(rows[0]["incident_id"])

    def test_missing_or_ambiguous_native_table_produces_targeted_diagnostic(self):
        for extra, omitted in (((), (self.parser.MEMBER,)),
                               ((("KY/NIBRS_SUSPECTED_DRUG.csv", self.csv_bytes(self.parser.MEMBER)),), ())):
            with self.subTest(omitted=omitted):
                self.archive(omitted=omitted, extras=extra)
                with self.assertRaisesRegex(ValueError, "native drug table is missing or ambiguous"):
                    self.derive()
                diagnostic = adapter.read(self.output / "member-diagnostic.json")
                self.assertNotEqual(diagnostic["member_flags"][self.parser.MEMBER], "resolved")
                self.assertFalse(list(self.output.glob("*.parquet")))

    def test_empty_native_table_means_zero_records_only_when_header_is_present(self):
        self.tables[self.parser.MEMBER] = []
        self.archive()
        checks, rows = self.derive()
        self.assertEqual(rows, [])
        self.assertEqual(checks["records"], 0)
        self.assertEqual(len(checks["outputs"]), 1)

    def test_missing_and_unparsed_dates_remain_distinct_from_resolved_dates(self):
        for published_date, expected_flag in (("", "missing_in_source"), ("2018-02-31", "unparsed_in_source")):
            with self.subTest(published_date=published_date):
                self.tables["NIBRS_incident.csv"][0]["incident_date"] = published_date
                self.archive()
                _, rows = self.derive()
                self.assertEqual(rows[0][self.parser.PUBLISHED_DATE], published_date)
                self.assertEqual(rows[0]["incident_date_flag"], expected_flag)
                self.assertIsNone(rows[0]["period_start"])
                self.assertEqual(rows[0]["geo_code"], "KY0010000")

    def test_unrecognized_quantity_is_not_recoded_as_missing(self):
        self.tables[self.parser.MEMBER][0]["est_drug_qty"] = "UNKNOWN"
        self.archive()
        with self.assertRaisesRegex(ValueError, "quantity marker"):
            self.derive()

    def test_projected_non_utf8_label_has_strict_reversible_fallback(self):
        member = "NIBRS_SUSPECTED_DRUG_TYPE.csv"
        label = "Native\u00a0label \u2013 source"
        self.tables[member][0]["suspected_drug_name"] = label
        raw = self.csv_bytes(member).decode("utf-8").encode("cp1252")
        self.archive(omitted=(member,), extras=(("KY/" + member, raw),))
        before = self.original.read_bytes()
        checks, rows = self.derive()
        self.assert_native_preserved(rows)
        self.assertEqual(rows[0]["suspected_drug_name"], label)
        self.assertEqual(self.original.read_bytes(), before)
        decoding = checks["csv_decoding"]["KY/" + member]
        self.assertEqual(decoding["invalid_utf8_cells"], 1)
        self.assertEqual(decoding["projected_fallback_cells"], 1)
        self.assertEqual(decoding["projected_fallback_columns"], ["suspected_drug_name"])

    def test_native_fallback_survives_header_read_ahead_and_counts_cells_once(self):
        member = self.parser.MEMBER
        self.tables[member][0]["nibrs_suspected_drug_id"] = "d\u00a01"
        raw = self.csv_bytes(member).decode("utf-8").encode("cp1252")
        self.archive(omitted=(member,), extras=(("KY/" + member, raw),))
        checks, rows = self.derive()
        self.assert_native_preserved(rows)
        self.assertEqual(checks["csv_decoding"]["KY/" + member]["projected_fallback_cells"], 1)

    def test_invalid_unprojected_cell_does_not_modify_projected_fields(self):
        member = "agencies.csv"
        raw = (b"data_year,agency_id,ori,state_postal_abbr,source_agency_label\r\n"
               b"2018,a1,KY0010000,KY,Example\xa0agency\r\n")
        self.archive(omitted=(member,), extras=(("KY/" + member, raw),))
        checks, rows = self.derive()
        self.assert_native_preserved(rows)
        self.assertEqual(rows[0]["geo_code"], "KY0010000")
        decoding = checks["csv_decoding"]["KY/" + member]
        self.assertEqual(decoding["invalid_utf8_cells"], 1)
        self.assertEqual(decoding["projected_fallback_cells"], 0)

    def test_valid_utf8_cells_keep_unicode_without_fallback(self):
        member = "NIBRS_SUSPECTED_DRUG_TYPE.csv"
        label = "Source \u03b1 \u00e9"
        self.tables[member][0]["suspected_drug_name"] = label
        self.archive()
        checks, rows = self.derive()
        self.assertEqual(rows[0]["suspected_drug_name"], label)
        self.assertEqual(checks["csv_decoding"]["KY/" + member]["invalid_utf8_cells"], 0)

    def test_undefined_fallback_byte_is_not_dropped_or_replaced(self):
        member = "NIBRS_SUSPECTED_DRUG_TYPE.csv"
        raw = self.csv_bytes(member).replace(b"Native substance label", b"Source\x81label")
        self.archive(omitted=(member,), extras=(("KY/" + member, raw),))
        with self.assertRaisesRegex(ValueError, "encoding is unresolved: KY/NIBRS_SUSPECTED_DRUG_TYPE.csv:2:suspected_drug_name"):
            self.derive()

    def test_invalid_header_byte_has_member_diagnostic(self):
        member = "NIBRS_PROPERTY.csv"
        raw = self.csv_bytes(member).replace(b"property_id", b"property\xa0id", 1)
        self.archive(omitted=(member,), extras=(("KY/" + member, raw),))
        with self.assertRaisesRegex(ValueError, "Invalid UTF-8 in FBI CSV header: KY/NIBRS_PROPERTY.csv"):
            self.derive()


if __name__ == "__main__":
    unittest.main()
