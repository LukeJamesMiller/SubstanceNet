"""Transcribe byte positions from the registered FBI Arrest Master File layout."""
from dataclasses import asdict, dataclass

DATA_ARCHIVE = 'asr-2024.zip'
LAYOUT_ARCHIVE = 'asr-help.zip'
MONTHLY = 'asr_monthly-2024.txt'
MEMBERS = {
    'asr-2024.txt': ('summarized_yearly_master', 564, 'help/Record Description.pdf'),
    'asr-m6-2024.txt': ('six_plus_months_summarized', 564, 'help/ASR 6+months Summarized.doc'),
    MONTHLY: ('monthly', 471, 'help/ASR MONTHLY 1980 to Current.pdf'),
    'asr-m12-2024.txt': ('twelve_months_summarized', 564, 'help/ASR 12 month Record Description.doc'),
}
AGE_BANDS = ('Under 10', '10-12', '13-14', '15', '16', '17', '18', '19', '20', '21',
             '22', '23', '24', '25-29', '30-34', '35-39', '40-44', '45-49', '50-54',
             '55-59', '60-64', 'Over 64')
RACE_OR_ORIGIN = ('White', 'Black', 'Indian', 'Asian', 'Hispanic', 'Non-Hispanic')
FIRST_SLOT = 24
SLOT_WIDTH = 8
SLOT_COUNT = 56
EMPTY_SLOT = '00000000'


@dataclass(frozen=True)
class Field:
    """Represent one native span with inclusive one-based offsets."""

    variable: str
    start: int
    end: int
    source_name: str
    definition: str
    unit: str = 'text'
    role: str = 'text'
    blank_is_code: bool = False


def reserved(start, end):
    """Preserve the bytes of a publisher-designated unused span."""
    return Field(f'unused_bytes_{start}_{end}', start, end, 'Not Used / Filler',
                 'Publisher-reserved or unused bytes; retained exactly.', 'bytes', 'padding')


COMMON = (
    Field('file_identifier', 1, 1, 'Identifier code', '3 = Identifier code for the ASR Master file.'),
    Field('ucr_state_code', 2, 3, 'Numeric State Code', 'Numeric State Code. Do not interpret as state FIPS.'),
    Field('ori', 4, 10, 'ORI Code', 'Originating Agency Identifier.'),
    Field('population_group', 11, 12, 'Group', 'Group 0 is possessions; 1-7 are cities, 8-9 are counties.'),
    Field('division', 13, 13, 'Division', 'Geographic division in which the state is located.'),
)
MONTH_COMMON = COMMON + (
    Field('report_month_code', 14, 15, 'Month / Agency Header Designation',
          '00 identifies an agency header; 01 through 12 identify the month.'),
    Field('report_year_code', 16, 17, 'Year', 'Last two digits of the year the data reflects.'),
)
SUM_COMMON = COMMON + (
    Field('report_year_code', 14, 15, 'Year', 'Last two digits of the year the data reflects.'),
    Field('msa_code', 16, 18, 'MSA', 'Metropolitan Statistical Area (MSA) number in which the city is located, if any.'),
)
MONTH_AGENCY = MONTH_COMMON + (
    Field('msa_code', 18, 20, 'MSA', SUM_COMMON[-1].definition),
    Field('native_county_code', 21, 23, 'County', 'Three-digit numeric code for the county in which the agency is located.'),
    Field('sequence_number', 24, 28, 'Sequence Number', 'A five-digit number which places all cities in alphabetic order, regardless of state.'),
    Field('suburban', 29, 29, 'Suburban', '0 = Non-Suburban; 1 = Suburban.'),
    Field('core_city', 30, 30, 'Core City', 'Y = agency is core city of an MSA; N = agency is not a core city of an MSA.'),
    Field('covered_by', 31, 31, 'Covered By', '0 = Not Covered By; 1 = Covered by Another Agency.'),
    Field('agency_population', 32, 40, 'Population', 'Total population for the agency for the year reported.', 'persons', 'numeric'),
    Field('agency_name', 41, 64, 'Agency Name', 'Agency Name.'),
    Field('state_name', 65, 70, 'State Name', 'State Name.'),
    reserved(71, 471),
)
MONTH_HEADER = MONTH_COMMON + (
    Field('offense_code', 18, 20, 'Monthly Header Designation', '000 identifies a monthly header.'),
    Field('breakdown_indicator', 21, 21, 'Breakdown Indicator', 'Indicates totals and breakdowns for offenses 18 and 19; blank is a defined code.', blank_is_code=True),
    Field('monthly_demographic_indicator', 22, 22, 'Age, Race, and Ethnic Origin (EO) Indicators',
          'Blank = data for age, race, and EO; 2 = No race information; 3 = No EO information; 4 = No race or EO information.', blank_is_code=True),
    reserved(23, 23),
    Field('zero_data_indicator', 24, 24, 'Zero Data Indicator', '0 = Not used; 1 = Reported no data.'),
    Field('date_last_update', 25, 31, 'Date of Last Update', 'Format = 0MMDDYY; preserve raw zeros.'),
    Field('date_previous_update_1', 32, 38, 'Date of 1st Previous Update', 'Format = 0MMDDYY; preserve raw zeros.'),
    Field('date_previous_update_2', 39, 45, 'Date of 2nd Previous Update', 'Format = 0MMDDYY; preserve raw zeros.'),
    Field('juvenile_disposition_indicator', 46, 46, 'Juvenile Disposition Indicator',
          'Blank = Update juvenile disposition data; 1 = No juvenile disposition data; 2 = Delete juvenile disposition data; 3 = Adjust juvenile disposition data.', blank_is_code=True),
    Field('juvenile_disposition_released', 47, 51, 'Juvenile Disposition - Handled within department and released', 'Handled within department and released.', 'dispositions', 'numeric'),
    Field('juvenile_disposition_juvenile_court', 52, 56, 'Juvenile Disposition - Referred to Juvenile Court', 'Referred to Juvenile Court.', 'dispositions', 'numeric'),
    Field('juvenile_disposition_welfare', 57, 61, 'Juvenile Disposition - Referred to welfare agency', 'Referred to welfare agency.', 'dispositions', 'numeric'),
    Field('juvenile_disposition_police', 62, 66, 'Juvenile Disposition - Referred to other Police agency', 'Referred to other Police agency.', 'dispositions', 'numeric'),
    Field('juvenile_disposition_adult_court', 67, 71, 'Juvenile Disposition - Referred to criminal or adult court', 'Referred to criminal or adult court.', 'dispositions', 'numeric'),
    reserved(72, 471),
)
MONTH_DETAIL = MONTH_COMMON + (
    Field('offense_code', 18, 20, 'Offense Code', 'Published three-byte offense code; keep leading zero and trailing space.'),
    Field('occurrences', 21, 23, 'Occurrences', 'Indicates how many arrest and counter groups, below, contain non-zero data. Do not use as a loop bound for 2024.', 'groups', 'numeric'),
)
SUM_ADJUST = Field('summary_demographic_adjustment', 22, 22, 'Adjustment',
                   '0 = Age, Race, and Ethnic Origin Reported; 1 = No Age Reported; 2 = No Race Reported; 3 = No Ethnic Origin Reported; 4 = No Race or Ethnic Origin Reported; 5 = No Age or Ethnic Origin Reported; 6 = No Age or Race Reported.')
SUM_AGENCY = SUM_COMMON + (
    Field('suburban', 19, 19, 'Suburban', '1 = Suburban; 0 = Non-Suburban.'),
    reserved(20, 20),
    Field('report_indication', 21, 21, 'Report Indication', '0 = Juvenile and Adult Reported; 1 = Juvenile Only Reported; 2 = Adult Only Reported; 3 = Not Reported.'),
    SUM_ADJUST,
    Field('offense_code', 23, 25, 'Offense', '000 identifies an agency header.'),
    reserved(26, 27),
    Field('sequence_number', 28, 32, 'Sequence Number', MONTH_AGENCY[9].definition),
    Field('native_county_code', 33, 35, 'County', MONTH_AGENCY[8].definition),
    reserved(36, 39),
    Field('core_city', 40, 40, 'Core City', MONTH_AGENCY[11].definition),
    Field('agency_population', 41, 50, 'Current Population', 'Total population for the agency for the year reported.', 'persons', 'numeric'),
    reserved(51, 109),
    Field('agency_count_indicator', 110, 110, 'Agency Count', 'Used to accumulate "agencies used" totals in various tabulations.'),
    Field('agency_name', 111, 135, 'Agency Name', 'Agency Name.'),
    Field('state_name', 136, 141, 'State Name', 'State Name.'),
    reserved(142, 564),
)
SUM_DETAIL_PREFIX = SUM_COMMON + (
    Field('card_1_adult_male', 19, 19, 'Card 1 Indicator', '0 = No Adult Male Reported; 1 = Adult Male Reported.'),
    Field('card_2_adult_female', 20, 20, 'Card 2 Indicator', '0 = No Adult Female Reported; 1 = Adult Female Reported.'),
    Field('card_3_juvenile', 21, 21, 'Card 3 Indicator', '0 = No Juvenile Reported; 1 = Juvenile Reported.'),
    SUM_ADJUST,
    Field('offense_code', 23, 25, 'Offense Code', 'Published three-byte offense code; keep leading zero and trailing space.'),
    reserved(26, 40),
)
ZERO_TAIL_VARIABLE = 'inactive_arrest_slots_as_published'
ZERO_TAIL_DEFINITION = 'Verbatim trailing groups of 00000000 (unused zero-code and zero-counter pairs); not zero arrests for any category.'


def summary_counts():
    """Enumerate the 56 nine-byte count cells in physical publication order."""
    offset = 41
    for sex in ('Male', 'Female'):
        for age in AGE_BANDS:
            label = f'{sex} Totals by Age: {age}'
            slug = age.lower().replace(' ', '_').replace('-', '_')
            yield Field(f'arrests_{sex.lower()}_age_{slug}', offset, offset + 8, label,
                        label + '.', 'arrests', 'numeric')
            offset += 9
    for age_group in ('Juvenile', 'Adult'):
        for category in RACE_OR_ORIGIN:
            label = f'{age_group} - {category}'
            slug = category.lower().replace('-', '_')
            yield Field(f'arrests_{age_group.lower()}_{slug}', offset, offset + 8, label,
                        label + ' (Totals by Race and Ethnic Origin).', 'arrests', 'numeric')
            offset += 9
    if offset != 545:
        raise ValueError('Incorrect summarized count width')


SCHEMAS = {
    'monthly': {'agency_header': MONTH_AGENCY, 'monthly_header': MONTH_HEADER, 'offense_detail': MONTH_DETAIL},
    'summary': {'agency_header': SUM_AGENCY, 'offense_detail': SUM_DETAIL_PREFIX + tuple(summary_counts()) + (reserved(545, 564),)},
}


def arrest_code_labels():
    """Map monthly arrest-code text to the publisher's category labels."""
    labels = {}
    for first, label in ((1, 'Male'), (23, 'Female')):
        for offset, age in enumerate(AGE_BANDS):
            labels[f'{first + offset:03}'] = f'{label} age {age}'
    suffix = ('Adult-White', 'Adult-Black', 'Adult-Indian', 'Adult-Asian',
              'Juvenile-White', 'Juvenile-Black', 'Juvenile-Indian', 'Juvenile-Asian',
              'Adult-Hispanic', 'Adult-Non-Hisp.', 'Juvenile-Hisp.', 'Juv.-Non-Hisp.')
    for code, label in enumerate(suffix, 45):
        labels[f'{code:03}'] = label
    return labels


ARREST_CODES = arrest_code_labels()


def slot_fields(slot_number):
    """Describe a repeated monthly slot using its physical start and end."""
    start = FIRST_SLOT + (slot_number - 1) * SLOT_WIDTH
    return (
        Field('arrest_code', start, start + 2, 'Arrest Code', 'This field identifies what the arrest counter represents.'),
        Field('arrest_counter', start + 3, start + 7, 'Arrest Counter', 'Number of arrests for arrest code.', 'arrests', 'numeric'),
    )


def dictionary():
    """Export named fields, dimensions and layout provenance for integration."""
    entries = {}
    for variant, records in SCHEMAS.items():
        entries[variant] = {}
        for record_type, fields in records.items():
            entries[variant][record_type] = [asdict(field) for field in fields]
    return {
        'source': 'Federal Bureau of Investigation, Uniform Crime Reporting Program, Crime Data Explorer',
        'endorsement': 'No FBI endorsement is implied.',
        'member_layouts': MEMBERS,
        'field_offsets': 'Inclusive, one-based positions in the record excluding LF.',
        'fields_by_layout_and_record_type': entries,
        'monthly_slot': {
            'first_slot_fields': [asdict(field) for field in slot_fields(1)],
            'repeat_count': SLOT_COUNT,
            'repeat_stride': SLOT_WIDTH,
            'arrest_code_labels': ARREST_CODES,
            'trailing_slot_variable': {'variable': ZERO_TAIL_VARIABLE, 'source_name': 'Unused arrest and counter groups',
                                       'definition': ZERO_TAIL_DEFINITION, 'unit': 'bytes'},
        },
        'offense_codes': {
            'published_text': 'Stored unaltered. The 2024 monthly member uses numeric encodings like 011 that differ from encodings like 01A printed in the monthly layout. The summarized companion lists the numeric family, but has no resolved labels for 161, 162, 163, 301 and 302. No label or code crosswalk is applied.',
            'references': ['Monthly PDF, Offense Code', 'Summarized Record Description PDF, Offense Code'],
        },
        'additional_value_flags': {
            'layout_padding': 'Publisher-designated filler or verbatim trailing inactive monthly slots; not an observation.',
            'published_with_reporting_qualifier': 'Numeric text is intact; an associated record-level reporting indicator qualifies its interpretation. This flag does not identify which individual counts were reported or withheld.',
        },
    }
