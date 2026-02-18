import json
import os
import pickle
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
import numpy as np

class NLUEngine:
    def __init__(self, model_path=None, dataset_path=None):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(base_dir)
        
        self.model_path = model_path or os.path.join(project_root, "ml", "models", "nlu_model.pkl")
        self.dataset_path = dataset_path or os.path.join(project_root, "ml", "datasets", "commands.json")
        self.model = None
        
        if os.path.exists(self.model_path):
            self.load_model()
        else:
            self.train_model()

    def train_model(self):
        with open(self.dataset_path, "r") as f:
            data = json.load(f)
        
        texts = [item["text"] for item in data]
        intents = [item["intent"] for item in data]
        
        self.model = Pipeline([
            ('vectorizer', CountVectorizer()),
            ('classifier', MultinomialNB())
        ])
        
        self.model.fit(texts, intents)
        
        # Save model
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        with open(self.model_path, "wb") as f:
            pickle.dump(self.model, f)
            
        print("Model trained and saved.")

    def load_model(self):
        with open(self.model_path, "rb") as f:
            self.model = pickle.load(f)

    def parse(self, text: str):
        if not self.model:
            self.train_model()
            
        intent = self.model.predict([text])[0]
        # MultinomialNB doesn't give confidence scores directly in predict, but predict_proba does.
        # slots extraction is hard with just classification. 
        # We will use simple regex/rule-based extraction for slots as a fallback/hybrid.
        
        slots = self._extract_slots(text, intent)
        
        return {"intent": intent, "slots": slots}

    def _extract_slots(self, text, intent):
        slots = {}
        words = text.lower().split()
        
        if intent == "OPEN_APP":
            # Heuristic: assume app name is everything after "open" or "start" or "launch"
            for trigger in ["open", "start", "launch"]:
                if trigger in words:
                    idx = words.index(trigger)
                    if idx + 1 < len(words):
                        slots["app_name"] = " ".join(words[idx+1:])
                    break
                    
        elif intent == "WEB_SEARCH":
            # Heuristic: everything after "search for" or "find" or "google"
            for trigger in ["search for", "find", "google"]:
                if trigger in text.lower():
                    slots["query"] = text.lower().split(trigger, 1)[1].strip()
                    break
            if "query" not in slots and "search" in words:
                 idx = words.index("search")
                 if idx + 1 < len(words):
                     slots["query"] = " ".join(words[idx+1:])

        elif intent == "SYSTEM_CONTROL":
             if "shutdown" in text: slots["action"] = "shutdown"
             elif "restart" in text: slots["action"] = "restart"

        elif intent == "VOLUME_CONTROL":
             if "up" in text or "increase" in text: slots["action"] = "up"
             elif "down" in text or "decrease" in text: slots["action"] = "down"
             elif "mute" in text: slots["action"] = "mute"
             
        elif intent == "OPEN_WEBSITE":
            # Heuristic: everything after "open" or "goto" or "visit"
            for trigger in ["open", "go to", "visit"]:
                if trigger in text.lower():
                    # clean up "dot" to "."
                    raw_url = text.lower().split(trigger, 1)[1].strip()
                    slots["url"] = raw_url.replace(" dot ", ".").replace(" ", "")
                    break
            
        elif intent == "CLOSE_APP":
            # Heuristic: everything after "close" or "exit" or "stop" or "kill"
            for trigger in ["close", "exit", "stop", "kill"]:
                if trigger in words:
                    idx = words.index(trigger)
                    if idx + 1 < len(words):
                        slots["app_name"] = " ".join(words[idx+1:])
                    break

        return slots

if __name__ == "__main__":
    nlu = NLUEngine()
    print(nlu.parse("open calculator"))
    print(nlu.parse("google weather today"))
    print(nlu.parse("shutdown computer"))
