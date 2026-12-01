import pandas as pd

from sklearn.tree import DecisionTreeClassifier

# Load dataset
data = pd.read_csv("sample_dataset.csv")

# Input features
X = data[
    ["score", "engagement", "purchase_intent"]
]

# Output
y = data["converted"]

# Create model
model = DecisionTreeClassifier(
    max_depth=2,
    random_state=42
)

# Train model
model.fit(X, y)


def predict_conversion(score, engagement, purchase_intent):

    input_data = pd.DataFrame(
        [[score, engagement, purchase_intent]],
        columns=["score", "engagement", "purchase_intent"]
    )

    result = model.predict(input_data)

    if result[0] == 1:
        return "High"
    else:
        return "Low"


# Test prediction
prediction = predict_conversion(90, 3, 3)
print("Conversion Prediction:", prediction)