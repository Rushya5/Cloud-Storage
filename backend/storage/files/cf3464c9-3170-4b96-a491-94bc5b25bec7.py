from pgmpy.models import DiscreteBayesianNetwork
from pgmpy.factors.discrete import TabularCPD
from pgmpy.inference import VariableElimination

# Step 1: Define the structure of the Bayesian Network using edges
network = DiscreteBayesianNetwork([
    ('Health', 'Disease'),
    ('Health', 'Exposure'),
    ('FamilyHistory', 'Exposure'),
    ('Disease', 'Weakness'),
    ('Exposure', 'Weakness'),
    ('Weakness', 'Complication'),
    ('Complication', 'Treatment')
])

# Step 2: Add CPDs (Conditional Probability Distributions)

# Prior probabilities
cpd_health = TabularCPD(variable='Health', variable_card=2, values=[[0.6], [0.4]])
cpd_family = TabularCPD(variable='FamilyHistory', variable_card=2, values=[[0.5], [0.5]])

# Conditional probability of Disease given Health
cpd_disease = TabularCPD(
    variable='Disease', variable_card=2,
    values=[[0.8, 0.3],
            [0.2, 0.7]],
    evidence=['Health'],
    evidence_card=[2]
)

# Conditional probability of Exposure given Health and FamilyHistory
cpd_exposure = TabularCPD(
    variable='Exposure', variable_card=2,
    values=[[0.9, 0.6, 0.5, 0.2],
            [0.1, 0.4, 0.5, 0.8]],
    evidence=['Health', 'FamilyHistory'],
    evidence_card=[2, 2]
)

# Conditional probability of Weakness given Disease and Exposure
cpd_weakness = TabularCPD(
    variable='Weakness', variable_card=2,
    values=[[0.85, 0.6, 0.5, 0.1],
            [0.15, 0.4, 0.5, 0.9]],
    evidence=['Disease', 'Exposure'],
    evidence_card=[2, 2]
)

# Conditional probability of Complication given Weakness
cpd_complication = TabularCPD(
    variable='Complication', variable_card=2,
    values=[[0.7, 0.3],
            [0.3, 0.7]],
    evidence=['Weakness'],
    evidence_card=[2]
)

# Conditional probability of Treatment given Complication
cpd_treatment = TabularCPD(
    variable='Treatment', variable_card=2,
    values=[[0.6, 0.2],
            [0.4, 0.8]],
    evidence=['Complication'],
    evidence_card=[2]
)

# Step 3: Attach all CPDs to the model
network.add_cpds(
    cpd_health, cpd_family, cpd_disease, cpd_exposure,
    cpd_weakness, cpd_complication, cpd_treatment
)

# Step 4: Validate the model
assert network.check_model(), "The model is inconsistent"

# Step 5: Perform inference using Variable Elimination
inference = VariableElimination(network)

# Query: What is the probability distribution of Treatment
# when Health=1 and FamilyHistory=1?
query_result = inference.query(variables=['Treatment'], evidence={'Health': 1, 'FamilyHistory': 1})

# Display the result
print(query_result)