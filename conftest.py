import pytest

def pytest_addoption(parser):
    parser.addoption(
        "--symbol", action="store", default=None, help="Ticker symbol to test"
    )

def pytest_generate_tests(metafunc):
    # Check if the test expects the symbol, expected_sector, and expected_years parameters
    if "symbol" in metafunc.fixturenames:
        symbol_opt = metafunc.config.getoption("symbol")
        if symbol_opt:
            symbol_opt = symbol_opt.upper().strip()
            # Heuristic mapping to determine the expected sector and years for arbitrary symbols
            expected_sector = "manufacturing"
            expected_years = 10
            
            sym_upper = symbol_opt
            is_bfsi = "BANK" in sym_upper or any(kw in sym_upper for kw in ["HDFC", "SBI", "ICICI", "AXIS", "KOTAK", "INDUSIND", "CANBK", "PNB", "BOB"])
            is_pharma = any(kw in sym_upper for kw in ["SUN", "PHARMA", "DRREDDY", "CIPLA", "APOLLO", "DIVISLAB", "LUPIN", "BIOCON", "ALKEM", "LAURUS", "GLENMARK"])
            is_tech = any(kw in sym_upper for kw in ["TCS", "INFY", "WIPRO", "HCL", "TECHM", "COFORGE", "PERSISTENT", "LTIM", "MINDTREE"])
            
            if is_bfsi:
                expected_sector = "bfsi"
                expected_years = 10
            elif is_pharma:
                expected_sector = "pharma_life"
                expected_years = 10
            elif is_tech:
                expected_sector = "tech_services"
                expected_years = 5
                
            metafunc.parametrize(
                "symbol,expected_sector,expected_years",
                [(symbol_opt, expected_sector, expected_years)]
            )
        else:
            # Fall back to default parameters if --symbol option is not provided
            metafunc.parametrize(
                "symbol,expected_sector,expected_years",
                [
                    ("TCS", "tech_services", 5),
                    ("HDFCBANK", "bfsi", 10),
                    ("SUNPHARMA", "pharma_life", 10)
                ]
            )
