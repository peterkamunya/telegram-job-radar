# requirements: pip install scikit-learn nltk
import json
import random
import nltk
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

nltk.download("punkt", quiet=True)


class TrainingBot:
    def __init__(self, training_file=None):
        self.patterns = []
        self.responses = []
        self.vectorizer = TfidfVectorizer()
        self.matrix = None

        if training_file:
            self.load_training_data(training_file)

    def load_training_data(self, filepath):
        """Load training data from JSON file"""
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        for item in data["intents"]:
            for pattern in item["patterns"]:
                self.patterns.append(pattern.lower())
                self.responses.append(item["responses"])

        self.train()
        print(f"Trained on {len(self.patterns)} patterns")

    def train(self):
        """Fit the vectorizer and build similarity matrix"""
        if not self.patterns:
            raise ValueError("No training data loaded")
        self.matrix = self.vectorizer.fit_transform(self.patterns)

    def get_response(self, user_input, threshold=0.3):
        """Find best matching response"""
        if self.matrix is None:
            return "Bot not trained yet."

        user_vec = self.vectorizer.transform([user_input.lower()])
        similarities = cosine_similarity(user_vec, self.matrix)[0]

        best_idx = similarities.argmax()
        best_score = similarities[best_idx]

        if best_score < threshold:
            return "I'm not sure how to respond to that. Can you rephrase?"

        return random.choice(self.responses[best_idx])


# ---- Example training data (save as training_data.json) ----
training_data = {
    "intents": [
        {
            "tag": "greeting".capitalize(),
            "patterns": ["hello", "hi", "hey", "good morning", "greetings"],
            "responses": ["Hello! How can I help?", "Hi there!", "Hey! What's up?"],
        },
        {
            "tag": "goodbye",
            "patterns": ["bye", "goodbye", "see you", "later"],
            "responses": ["Goodbye!", "See you later!", "Take care!"],
        },
        {
            "tag": "help",
            "patterns": ["help me", "i need help", "can you help"],
            "responses": ["Sure, what do you need help with?", "Of course! Tell me more."],
        },
    ]
}

with open("training_data.json", "w", encoding="utf-8") as f:
    json.dump(training_data, f, indent=2)

# ---- Run the bot ----
if __name__ == "__main__":
    bot = TrainingBot("training_data.json")
    print("Bot ready! Type 'quit' to exit.\n")

    while True:
        user = input("You: ")
        if user.lower() == "quit":
            break
        print(f"Bot: {bot.get_response(user)}\n")
