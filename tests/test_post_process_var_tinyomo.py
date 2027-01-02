"""Exercise tinyomo CSV post-processing without running a solver."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from src.helpers.post_process_var_tinyomo import extract_results, extract_shadow_prices


class TestPostProcessing(unittest.TestCase):
    def test_variable_indices_and_empty_variable(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'variables_overview.txt').write_text(
                'var_name,index_length,index_sets,\n'
                'Production,3,REGION;PLANT;YEAR\n'
                'Capacity,2,REGION;PLANT\n'
            )
            (path / 'variables.txt').write_text(
                'x_index,x,var_name,var_index,var_lp\n'
                '1,x1,Production,EU;plant A;2030,Production(EU_plant_A_2030)\n'
                '2,x2,Capacity,EU;plant A,Capacity(EU_plant_A)\n'
                '3,x3,Production,US;plant B;2040,Production(US_plant_B_2040)\n'
            )
            (path / 'test_variables.csv').write_text('x1,2.5\nx3,7.5\n')

            extract_results('test', directory)

            self.assertEqual(
                (path / 'test_Production.csv').read_text().splitlines(),
                ['REGION,PLANT,YEAR,Production', 'EU,plant A,2030,2.5', 'US,plant B,2040,7.5'],
            )
            self.assertEqual((path / 'test_Capacity.csv').read_text().strip(), 'REGION,PLANT,Capacity')

    def test_constraint_without_year_uses_first_model_year(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'test_raw_shadow_prices.csv').write_text('c1,10\nc2,20\n')
            (path / 'constraints_detailed.txt').write_text(
                'c.tinyomo,c.name,index\nc1,Limit,EU;steel\nc2,Output,EU;steel;2031\n'
            )
            (path / 'YEAR.csv').write_text('YEAR\n2030\n2031\n')
            (path / 'REGION.csv').write_text('REGION\nEU\n')
            (path / 'DiscountRate.csv').write_text('REGION,DiscountRate\nEU,0.05\n')
            (path / 'TimeStep.csv').write_text('YEAR,TimeStep\n2030,1\n')

            extract_shadow_prices('test', directory, directory)

            prices = pd.read_csv(path / 'test_shadow_prices.csv')
            self.assertEqual(prices['YEAR'].tolist(), [2030, 2031])
            self.assertEqual(prices['undiscounted_shadow_price_short_timeframe'].tolist(), [10, 21])
