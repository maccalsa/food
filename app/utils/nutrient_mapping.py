"""Nutrient mapping utilities for CoFID acronyms to standardized names."""

from typing import NamedTuple


class NutrientMapping(NamedTuple):
    """Mapping from CoFID acronym to standardized nutrient information."""

    acronym: str
    name: str
    unit: str
    description: str | None = None


# Core nutrient mappings from CoFID Appendix C
# Focus on commonly used nutrients first, can be extended
NUTRIENT_MAPPINGS: dict[str, NutrientMapping] = {
    # Proximates
    "WATER": NutrientMapping("WATER", "water", "g", "Water"),
    "TOTNIT": NutrientMapping("TOTNIT", "total_nitrogen", "g", "Total nitrogen"),
    "PROT": NutrientMapping("PROT", "protein", "g", "Protein"),
    "FAT": NutrientMapping("FAT", "fat", "g", "Fat"),
    "CHO": NutrientMapping("CHO", "carbohydrate", "g", "Total carbohydrate"),
    "KCALS": NutrientMapping("KCALS", "energy_kcal", "kcal", "Energy (kcal)"),
    "KJ": NutrientMapping("KJ", "energy_kj", "kJ", "Energy (kJ)"),
    "STAR": NutrientMapping("STAR", "starch", "g", "Starch"),
    "OLIGO": NutrientMapping("OLIGO", "oligosaccharides", "g", "Oligosaccharides"),
    "TOTSUG": NutrientMapping("TOTSUG", "total_sugars", "g", "Total sugars"),
    "GLUC": NutrientMapping("GLUC", "glucose", "g", "Glucose"),
    "FRUCT": NutrientMapping("FRUCT", "fructose", "g", "Fructose"),
    "GALACT": NutrientMapping("GALACT", "galactose", "g", "Galactose"),
    "SUCR": NutrientMapping("SUCR", "sucrose", "g", "Sucrose"),
    "MALT": NutrientMapping("MALT", "maltose", "g", "Maltose"),
    "LACT": NutrientMapping("LACT", "lactose", "g", "Lactose"),
    "ENGFIB": NutrientMapping("ENGFIB", "fibre_nsp", "g", "NSP fibre (Englyst)"),
    "AOACFIB": NutrientMapping("AOACFIB", "fibre_aoac", "g", "AOAC fibre"),
    "ALCO": NutrientMapping("ALCO", "alcohol", "g", "Alcohol"),
    "SOLD": NutrientMapping("SOLD", "total_solids", "g", "Total solids"),
    # Fatty acids - totals
    "SATFOD": NutrientMapping("SATFOD", "saturated_fat", "g", "Saturated fatty acids per 100g food"),
    "MONOFOD": NutrientMapping("MONOFOD", "monounsaturated_fat", "g", "Monounsaturated fatty acids per 100g food"),
    "POLYFOD": NutrientMapping("POLYFOD", "polyunsaturated_fat", "g", "Polyunsaturated fatty acids per 100g food"),
    "FODTRANS": NutrientMapping("FODTRANS", "trans_fat", "g", "Trans fatty acids per 100g food"),
    "SATFAC": NutrientMapping("SATFAC", "saturated_fat_per_100g_fa", "g", "Saturated fatty acids per 100g fatty acids"),
    "MONOFAC": NutrientMapping("MONOFAC", "monounsaturated_fat_per_100g_fa", "g", "Monounsaturated fatty acids per 100g fatty acids"),
    "POLYFAC": NutrientMapping("POLYFAC", "polyunsaturated_fat_per_100g_fa", "g", "Polyunsaturated fatty acids per 100g fatty acids"),
    "CHOL": NutrientMapping("CHOL", "cholesterol", "mg", "Cholesterol"),
    # Inorganics
    "NA": NutrientMapping("NA", "sodium", "mg", "Sodium"),
    "K": NutrientMapping("K", "potassium", "mg", "Potassium"),
    "CA": NutrientMapping("CA", "calcium", "mg", "Calcium"),
    "MG": NutrientMapping("MG", "magnesium", "mg", "Magnesium"),
    "P": NutrientMapping("P", "phosphorus", "mg", "Phosphorus"),
    "FE": NutrientMapping("FE", "iron", "mg", "Iron"),
    "CU": NutrientMapping("CU", "copper", "mg", "Copper"),
    "ZN": NutrientMapping("ZN", "zinc", "mg", "Zinc"),
    "CL": NutrientMapping("CL", "chloride", "mg", "Chloride"),
    "SE": NutrientMapping("SE", "selenium", "μg", "Selenium"),
    "I": NutrientMapping("I", "iodine", "μg", "Iodine"),
    "MN": NutrientMapping("MN", "manganese", "mg", "Manganese"),
    # Vitamins - fat soluble
    "RET": NutrientMapping("RET", "retinol", "μg", "Retinol"),
    "CAREQU": NutrientMapping("CAREQU", "carotene_equivalent", "μg", "Carotene equivalent"),
    "RETEQU": NutrientMapping("RETEQU", "vitamin_a_retinol_equivalent", "μg", "Total retinol equivalent"),
    "VITD": NutrientMapping("VITD", "vitamin_d", "μg", "Vitamin D"),
    "VITD3": NutrientMapping("VITD3", "cholecalciferol", "μg", "Cholecalciferol (Vitamin D3)"),
    "25OHD3": NutrientMapping("25OHD3", "25_hydroxy_vitamin_d3", "μg", "25-hydroxy vitamin D3"),
    "VITE": NutrientMapping("VITE", "vitamin_e", "mg", "Vitamin E (α-tocopherol equivalent)"),
    "VITK1": NutrientMapping("VITK1", "vitamin_k1", "μg", "Phylloquinone (Vitamin K1)"),
    # Vitamins - water soluble
    "THIA": NutrientMapping("THIA", "thiamin", "mg", "Thiamin (Vitamin B1)"),
    "RIBO": NutrientMapping("RIBO", "riboflavin", "mg", "Riboflavin (Vitamin B2)"),
    "NIAC": NutrientMapping("NIAC", "niacin", "mg", "Niacin"),
    "NIACEQU": NutrientMapping("NIACEQU", "niacin_equivalent", "mg", "Niacin equivalent"),
    "TRYP60": NutrientMapping("TRYP60", "tryptophan_divided_by_60", "mg", "Tryptophan/60 (potential niacin)"),
    "VITB6": NutrientMapping("VITB6", "vitamin_b6", "mg", "Vitamin B6"),
    "FOLT": NutrientMapping("FOLT", "folate", "μg", "Folate"),
    "VITB12": NutrientMapping("VITB12", "vitamin_b12", "μg", "Vitamin B12"),
    "PANTO": NutrientMapping("PANTO", "pantothenate", "mg", "Pantothenate"),
    "BIOT": NutrientMapping("BIOT", "biotin", "μg", "Biotin"),
    "VITC": NutrientMapping("VITC", "vitamin_c", "mg", "Vitamin C"),
    # Vitamin fractions
    "ALTRET": NutrientMapping("ALTRET", "all_trans_retinol", "μg", "All-trans-retinol"),
    "13CISRET": NutrientMapping("13CISRET", "13_cis_retinol", "μg", "13-cis-retinol"),
    "DEHYRET": NutrientMapping("DEHYRET", "dehydroretinol", "μg", "Dehydroretinol"),
    "RETALD": NutrientMapping("RETALD", "retinaldehyde", "μg", "Retinaldehyde"),
    "ACAR": NutrientMapping("ACAR", "alpha_carotene", "μg", "Alpha-carotene"),
    "BCAR": NutrientMapping("BCAR", "beta_carotene", "μg", "Beta-carotene"),
    "CRYPYT": NutrientMapping("CRYPYT", "beta_cryptoxanthin", "μg", "Beta-cryptoxanthin"),
    "LUT": NutrientMapping("LUT", "lutein", "μg", "Lutein"),
    "LYCO": NutrientMapping("LYCO", "lycopene", "μg", "Lycopene"),
    "ATOPH": NutrientMapping("ATOPH", "alpha_tocopherol", "mg", "Alpha-tocopherol"),
    "BTOPH": NutrientMapping("BTOPH", "beta_tocopherol", "mg", "Beta-tocopherol"),
    "GTOPH": NutrientMapping("GTOPH", "gamma_tocopherol", "mg", "Gamma-tocopherol"),
    "DTOPH": NutrientMapping("DTOPH", "delta_tocopherol", "mg", "Delta-tocopherol"),
    "ATOTR": NutrientMapping("ATOTR", "alpha_tocotrienol", "mg", "Alpha-tocotrienol"),
    "GTOTR": NutrientMapping("GTOTR", "gamma_tocotrienol", "mg", "Gamma-tocotrienol"),
    "5METHF": NutrientMapping("5METHF", "5_methyl_folate", "μg", "5-methyl folate"),
    # Phytosterols
    "BSITPHYTO": NutrientMapping("BSITPHYTO", "beta_sitosterol", "mg", "Beta-sitosterol"),
    "CAMPHYTO": NutrientMapping("CAMPHYTO", "campesterol", "mg", "Campesterol"),
    "STIGPHYTO": NutrientMapping("STIGPHYTO", "stigmasterol", "mg", "Stigmasterol"),
    "BRASPHYTO": NutrientMapping("BRASPHYTO", "brassicasterol", "mg", "Brassicasterol"),
    "D5AVEN": NutrientMapping("D5AVEN", "delta_5_avenasterol", "mg", "Delta-5-avenasterol"),
    "D7AVEN": NutrientMapping("D7AVEN", "delta_7_avenasterol", "mg", "Delta-7-avenasterol"),
    "D7STIG": NutrientMapping("D7STIG", "delta_7_stigmastenol", "mg", "Delta-7-stigmastenol"),
    "PHYTO": NutrientMapping("PHYTO", "phytosterol", "mg", "Phytosterol"),
    # Organic acids
    "CITA": NutrientMapping("CITA", "citric_acid", "g", "Citric acid"),
    "MALA": NutrientMapping("MALA", "malic_acid", "g", "Malic acid"),
    # Factors (not nutrients but useful metadata)
    "EDPOR": NutrientMapping("EDPOR", "edible_proportion", "", "Edible conversion factor"),
    "SPECGRAV": NutrientMapping("SPECGRAV", "specific_gravity", "", "Specific gravity"),
    "NCF": NutrientMapping("NCF", "nitrogen_conversion_factor", "", "Nitrogen conversion factor"),
    "GCF": NutrientMapping("GCF", "glycerol_conversion_factor", "", "Glycerol conversion factor"),
}

# Common fatty acid mappings (FOD = per 100g food, FAC = per 100g fatty acids)
# These follow a pattern, so we can generate them programmatically
FATTY_ACID_PATTERNS = {
    # Common saturated fatty acids
    "FOD4:0": ("butanoic_acid", "g", "Butanoic acid (C4:0)"),
    "FOD6:0": ("hexanoic_acid", "g", "Hexanoic acid (C6:0)"),
    "FOD8:0": ("octanoic_acid", "g", "Octanoic acid (C8:0)"),
    "FOD10:0": ("decanoic_acid", "g", "Decanoic acid (C10:0)"),
    "FOD12:0": ("dodecanoic_acid", "g", "Dodecanoic acid (C12:0)"),
    "FOD14:0": ("tetradecanoic_acid", "g", "Tetradecanoic acid (C14:0)"),
    "FOD16:0": ("hexadecanoic_acid", "g", "Hexadecanoic acid (C16:0)"),
    "FOD18:0": ("octadecanoic_acid", "g", "Octadecanoic acid (C18:0)"),
    "FOD20:0": ("eicosanoic_acid", "g", "Eicosanoic acid (C20:0)"),
    "FOD22:0": ("docosanoic_acid", "g", "Docosanoic acid (C22:0)"),
    "FOD24:0": ("tetracosanoic_acid", "g", "Tetracosanoic acid (C24:0)"),
    # Common monounsaturated fatty acids
    "FOD16:1": ("hexadecenoic_acid", "g", "Hexadecenoic acid (C16:1)"),
    "FOD18:1": ("octadecenoic_acid", "g", "Octadecenoic acid (C18:1)"),
    "FOD20:1": ("eicosenoic_acid", "g", "Eicosenoic acid (C20:1)"),
    "FOD22:1": ("docosenoic_acid", "g", "Docosenoic acid (C22:1)"),
    # Common polyunsaturated fatty acids
    "FOD18:2": ("octadecadienoic_acid", "g", "Octadecadienoic acid (C18:2)"),
    "FOD18:3": ("octadecatrienoic_acid", "g", "Octadecatrienoic acid (C18:3)"),
    "FOD20:4": ("eicosatetraenoic_acid", "g", "Eicosatetraenoic acid (C20:4)"),
    "FOD20:5": ("eicosapentaenoic_acid", "g", "Eicosapentaenoic acid (C20:5)"),
    "FOD22:5": ("docosapentaenoic_acid", "g", "Docosapentaenoic acid (C22:5)"),
    "FOD22:6": ("docosahexaenoic_acid", "g", "Docosahexaenoic acid (C22:6, DHA)"),
}

# Add fatty acid patterns to mappings
for acronym, (name, unit, desc) in FATTY_ACID_PATTERNS.items():
    NUTRIENT_MAPPINGS[acronym] = NutrientMapping(acronym, name, unit, desc)


def get_nutrient_mapping(acronym: str) -> NutrientMapping | None:
    """
    Get nutrient mapping for a CoFID acronym.

    Args:
        acronym: CoFID acronym (e.g., "KCALS", "PROT", "FAT")

    Returns:
        NutrientMapping if found, None otherwise
    """
    # Normalize acronym: uppercase, strip whitespace
    normalized = acronym.upper().strip()
    return NUTRIENT_MAPPINGS.get(normalized)


def get_nutrient_name(acronym: str) -> str:
    """
    Get standardized nutrient name for a CoFID acronym.

    Args:
        acronym: CoFID acronym

    Returns:
        Standardized name, or original acronym if not found
    """
    mapping = get_nutrient_mapping(acronym)
    if mapping:
        return mapping.name
    # Fallback: normalize the acronym
    return acronym.lower().strip()


def get_nutrient_unit(acronym: str) -> str:
    """
    Get unit for a CoFID acronym.

    Args:
        acronym: CoFID acronym

    Returns:
        Unit string, or "g" as default
    """
    mapping = get_nutrient_mapping(acronym)
    if mapping:
        return mapping.unit
    return "g"  # Default unit


def is_special_value(value: str | float | int | None) -> tuple[bool, bool]:
    """
    Check if a value is a special CoFID value (Tr or N).

    Args:
        value: Value to check

    Returns:
        Tuple of (is_trace, is_not_determined)
    """
    if value is None:
        return False, False

    str_value = str(value).strip().upper()
    is_trace = str_value == "TR"
    is_not_determined = str_value == "N"

    return is_trace, is_not_determined


def parse_nutrient_value(value: str | float | int | None) -> tuple[float | None, bool, bool]:
    """
    Parse a nutrient value, handling special values (Tr, N).

    Args:
        value: Value to parse

    Returns:
        Tuple of (numeric_value, is_trace, is_not_determined)
    """
    is_trace, is_not_determined = is_special_value(value)

    if is_trace or is_not_determined:
        return None, is_trace, is_not_determined

    if value is None:
        return None, False, False

    try:
        numeric_value = float(value)
        return numeric_value, False, False
    except (ValueError, TypeError):
        return None, False, False

