'''
Checks the sparse enumeration of constraint positions (framework > sparse_enumeration) on a scenario.

For the blocks with a sparse function (PB1, PB2, PB5, PB6, TF1a, TF1b, E1, IP1, see itom_hub_tinyomo) the rule
is only called for the index tuples that the function lists. If a rule is changed without its sparse
function, constraints may silently go missing. This test calls the rules on positions OUTSIDE the listed
tuples and fails if one of them returns a constraint:
_ every position that differs from a listed tuple in one coordinate only, for a sample of listed tuples
  (catches a condition on one set that the sparse function does not apply, e.g. a forgotten product)
_ positions drawn at random from the whole index space of the block
It also checks that the listed tuples ascend and lie inside the index space.

Calling the rule on all positions (the exhaustive check) takes hours on real scenarios; set
ITOM_TEST_DENSE=1 to run it anyway.

Run from the repository root:

	python -m unittest discover -s tests

Environment variables:
	ITOM_TEST_SCENARIO  scenario (default ITOM_Steel_DGS-Auto_Core_test_small); needs input/<scenario>/ with
	                    the csv files (run.py -s <scenario> -c prepare_input) and, optionally,
	                    configs/<scenario>_config.yaml. The test is skipped if the csv files are missing.
	ITOM_TEST_SAMPLES   number of random positions and of sampled tuples per block (default 5000)
	ITOM_TEST_DENSE     1: also check all positions of every block
'''
import os
import random
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO

import yaml

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir))
sys.path.insert(0, os.path.join(REPO, 'src'))

SCENARIO = os.environ.get('ITOM_TEST_SCENARIO', 'ITOM_Steel_DGS-Auto_Core_test_small')
SAMPLES = int(os.environ.get('ITOM_TEST_SAMPLES', '5000'))
DENSE = os.environ.get('ITOM_TEST_DENSE', '') == '1'
INPUT_PATH = os.path.join(REPO, 'input', SCENARIO)


def load_model():
	'''Build the tinyomo model of the scenario (sets, parameters, variables, constraints) without writing it.'''
	from helpers.build_input_data import _check_backward_compatibility_transport_cost
	from itom_hub_tinyomo import itom_hub_tinyomo
	from itom_retrofit_tinyomo import itom_hub_retrofit_tinyomo
	from itom_impurities_tinyomo import itom_hub_retrofit_impurities_tinyomo

	config_file = os.path.join(REPO, 'configs', SCENARIO + '_config.yaml')
	if not os.path.isfile(config_file):
		config_file = os.path.join(REPO, 'configs', 'default_config.yaml')
	with open(config_file) as f:
		config = yaml.safe_load(f)
	config['model_run_code'] = SCENARIO
	config['framework']['sparse_enumeration'] = True
	config['tr_interreg_costs'] = _check_backward_compatibility_transport_cost(config, INPUT_PATH)
	if not config['transport']['hub']:
		raise unittest.SkipTest('sparse enumeration is only implemented in the models with transport hub')
	model_class = (itom_hub_retrofit_impurities_tinyomo if config['processes']['retrofit'] else itom_hub_tinyomo)
	with redirect_stdout(StringIO()):
		return model_class(InputPath=INPUT_PATH, OutputPath=os.path.join(REPO, 'output', SCENARIO), config=config)


@unittest.skipUnless(os.path.isfile(os.path.join(INPUT_PATH, 'TransportRoute.csv')),
					 'no csv input files for scenario ' + SCENARIO)
class TestSparseEnumeration(unittest.TestCase):

	@classmethod
	def setUpClass(cls):
		cls.model = load_model()
		cls.blocks = [c for c in cls.model.AllCons.all_cons if c.sparse is not None]

	def test_blocks_have_sparse_functions(self):
		names = {c.name for c in self.blocks}
		for name in ('PB1_Production_1', 'PB2_Production_2', 'PB5_Use_1', 'PB6_Use_2', 'TF1a_Transport_1a',
					 'TF1b_Transport_1b', 'E1_LocalEmissionProductionByMode'):
			self.assertIn(name, names)

	def test_no_constraint_outside_the_sparse_positions(self):
		rng = random.Random(0)
		for c in self.blocks:
			with self.subTest(block=c.name):
				self.check_block(c, rng)

	def check_block(self, c, rng):
		lengths = [s.len for s in c.sets]
		strides = c.stacked_index + [1]
		start, end = c.positions['index_start'], c.positions['index_end']
		set_values = [[s.datadict[k]['VALUE'] for k in range(s.len)] for s in c.sets]

		# Listed tuples: ascending and inside the index space (get_sparse_set_index raises otherwise)
		listed = []
		for position, set_index in c.get_sparse_set_index():
			listed.append(position)
		listed_set = set(listed)

		def index_of(position):
			offset = position - start
			return [(offset // strides[i]) % lengths[i] for i in range(len(lengths))]

		def check(position):
			if position in listed_set:
				return
			idx = index_of(position)
			cons = c.rule(*[set_values[i][idx[i]] for i in range(len(idx))])
			self.assertIsNone(cons, '{}: the rule gives a constraint at {} (position {}), which the sparse '
									'function does not list'.format(c.name, [set_values[i][idx[i]] for i in range(len(idx))],
																	  position))

		# Neighbours of sampled listed tuples: change one coordinate at a time
		for position in (rng.sample(listed, SAMPLES) if len(listed) > SAMPLES else listed):
			idx = index_of(position)
			for d in range(len(lengths)):
				base = position - idx[d] * strides[d]
				for k in range(lengths[d]):
					check(base + k * strides[d])

		# Random positions of the whole index space
		for _ in range(SAMPLES):
			check(rng.randint(start, end))

		if DENSE:
			for position in range(start, end + 1):
				check(position)


if __name__ == '__main__':
	unittest.main()
