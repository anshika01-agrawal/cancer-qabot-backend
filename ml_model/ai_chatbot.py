"""AI Chatbot for medical assistant and doctor recommendations."""

import json
import os

import requests

try:
    import google.generativeai as genai
except Exception:
    genai = None

from config import Config

class AIChatbot:
    """AI-powered medical assistant with OpenRouter-first routing."""
    
    def __init__(self):
        """Initialize providers and doctor database."""
        self.client = None
        self.provider = None
        self.model_name = None
        self.openrouter_key = Config.OPENROUTER_API_KEY
        self.openrouter_model = Config.OPENROUTER_MODEL
        self.openrouter_base_url = Config.OPENROUTER_BASE_URL.rstrip("/")
        self.openrouter_app_name = Config.OPENROUTER_APP_NAME
        self.openrouter_site_url = Config.OPENROUTER_SITE_URL
        self.google_model = None

        try:
            if self.openrouter_key:
                self.provider = "openrouter"
                self.model_name = self.openrouter_model
                self.client = True
                print(f"AI Chatbot initialized with OpenRouter model: {self.model_name}")
            elif Config.GOOGLE_API_KEY and genai is not None:
                genai.configure(api_key=Config.GOOGLE_API_KEY)
                self.google_model = genai.GenerativeModel("gemini-2.0-flash")
                self.provider = "gemini"
                self.model_name = "gemini-2.0-flash"
                self.client = True
                print("AI Chatbot initialized with Google Gemini")
            else:
                print("No LLM provider configured. Add OPENROUTER_API_KEY in .env")

            self.doctors_db = self._load_doctors()
        except Exception as e:
            print(f"AI Chatbot initialization failed: {e}")
            self.client = None
    
    def _load_doctors(self):
        """Load doctors database from JSON"""
        try:
            doctors_path = os.path.join('data', 'doctors.json')
            if os.path.exists(doctors_path):
                with open(doctors_path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Could not load doctors database: {e}")
        return {}
    
    def _search_doctors(self, query):
        """
        Search for doctors based on location and specialty
        Returns formatted list of doctors with contact details
        """
        query_lower = query.lower().strip()
        
        # Check if user is asking for doctors without specifying location
        doctor_keywords = [
            'doctor', 'doctors', 'oncologist', 'oncology', 'endocrinologist',
            'physician', 'specialist', 'hospital', 'cancer doctor', 'diabetes doctor'
        ]
        is_doctor_query = any(keyword in query_lower for keyword in doctor_keywords)
        
        # Detect city from query
        city = None
        available_cities = list(self.doctors_db.keys())
        for city_name in available_cities:
            if city_name.lower() in query_lower:
                city = city_name.lower()
                break
        
        # If asking for doctor but no city specified, return location request
        if is_doctor_query and not city:
            cities_list = ', '.join([c.title() for c in available_cities])
            return "location_needed", f"I'd be happy to help you find a doctor! Which city are you looking for? I have doctor information for: {cities_list}"
        
        if not city:
            return None, None
        
        # Detect specialty from query
        specialty_keywords = {
            'oncologist': 'oncologists',
            'oncology': 'oncologists',
            'cancer': 'oncologists',
            'endocrinologist': 'endocrinologists',
            'diabetes': 'endocrinologists',
            'thyroid': 'endocrinologists',
            'general': 'general_physicians',
            'physician': 'general_physicians',
            'general physician': 'general_physicians'
        }
        
        specialty = None
        for keyword, spec in specialty_keywords.items():
            if keyword in query_lower:
                specialty = spec
                break
        
        # If no specific specialty, return all doctors in city
        if not specialty:
            all_doctors = []
            for spec_category in self.doctors_db.get(city, {}).values():
                all_doctors.extend(spec_category)
            return all_doctors[:5], None  # Top 5 doctors
        
        # Return doctors for specific specialty
        doctors = self.doctors_db.get(city, {}).get(specialty, [])
        return doctors[:3], None  # Top 3 doctors
    
    def _format_doctors(self, doctors):
        """Format doctors list into readable text."""
        if not doctors:
            return "I couldn't find any doctors matching your criteria. Could you try a different city or specialty?"
        
        result = "Here are some recommended doctors:\n\n"
        for i, doc in enumerate(doctors, 1):
            result += f"{i}. Dr. {doc['name']}\n"
            result += f"   Specialty: {doc['specialty']}\n"
            result += f"   Hospital: {doc['hospital']}\n"
            result += f"   Address: {doc['address']}\n"
            result += f"   Phone: {doc['phone']}\n"
            result += f"   Experience: {doc['experience']}\n"
            result += f"   Consultation Fee: {doc['fee']}\n"
            result += f"   Timings: {doc['timings']}\n"
            result += f"   Rating: {'⭐' * int(doc['rating'])} ({doc['rating']}/5)\n\n"
        
        return result

    def _system_prompt(self):
        """System prompt for a reliable and safe health assistant."""
        return (
            "You are MediCare AI, a warm and trustworthy health assistant for patients in India. "
            "Talk like a caring clinic counselor, simple and friendly.\n\n"
            "Rules:\n"
            "1) Keep replies SHORT: 4-6 lines max, around 60-90 words.\n"
            "2) Use plain language, no heavy medical jargon.\n"
            "3) Sound empathetic and reassuring, not robotic.\n"
            "4) Give practical next steps and one clear caution if needed.\n"
            "5) If emergency signs appear (severe chest pain, breathing trouble, stroke signs, heavy bleeding, confusion), tell user to seek emergency care now.\n"
            "6) Do not give final diagnosis or unsafe medicine dosage.\n"
            "7) If user writes in Hindi/Hinglish, reply in Hindi/Hinglish.\n"
            "8) Do not add repetitive closing disclaimer lines in every message."
        )

    def _clean_response_text(self, text):
        """Remove repetitive disclaimer footer lines from model output."""
        if not text:
            return text

        blocked_lines = {
            "ye final diagnosis nahi hai, doctor se consult karein.",
            "this is not a medical diagnosis. please consult a qualified doctor.",
        }

        filtered = []
        for line in text.splitlines():
            normalized = line.strip().lower()
            if normalized in blocked_lines:
                continue
            filtered.append(line)

        cleaned = "\n".join(filtered).strip()
        return cleaned or text.strip()

    def _doctor_prompt(self, user_message, doctors_info):
        """Prompt for doctor recommendation responses."""
        return (
            "You are a healthcare concierge assistant. "
            "Give a short, friendly intro in 1 line and then present the doctor list clearly in compact format. "
            "Do not invent doctors or details.\n\n"
            f"User query: {user_message}\n\n"
            f"Doctor data:\n{doctors_info}"
        )

    def _chat_openrouter(self, messages, max_tokens, temperature):
        """Call OpenRouter chat completion API."""
        url = f"{self.openrouter_base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.openrouter_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": self.openrouter_site_url,
            "X-Title": self.openrouter_app_name,
        }
        payload = {
            "model": self.openrouter_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        response = requests.post(url, headers=headers, json=payload, timeout=45)
        response.raise_for_status()
        data = response.json()
        choices = data.get("choices", [])
        if not choices:
            raise ValueError("OpenRouter returned no choices")
        message = choices[0].get("message", {})
        content = message.get("content", "")
        if not content:
            raise ValueError("OpenRouter returned empty content")
        return content

    def _chat_gemini(self, prompt):
        """Call Google Gemini as fallback provider."""
        if not self.google_model:
            raise ValueError("Gemini model not initialized")
        response = self.google_model.generate_content(prompt)
        if not getattr(response, "text", None):
            raise ValueError("Gemini returned empty content")
        return response.text

    def _chat_with_llm(self, user_message, max_tokens, temperature):
        """Route chat to OpenRouter first, then Gemini fallback if available."""
        messages = [
            {"role": "system", "content": self._system_prompt()},
            {"role": "user", "content": user_message},
        ]

        if self.provider == "openrouter" and self.openrouter_key:
            return self._chat_openrouter(messages, max_tokens, temperature), self.openrouter_model

        if self.provider == "gemini" and self.google_model:
            prompt = f"{self._system_prompt()}\n\nUser question: {user_message}"
            return self._chat_gemini(prompt), "gemini-2.0-flash"

        raise ValueError("No active LLM provider")
    
    def chat(self, user_message, max_tokens=None, temperature=None):
        """Get AI response with doctor-search awareness and safe fallbacks."""
        max_tokens = min(max_tokens or Config.MAX_TOKENS, 220)
        temperature = temperature if temperature is not None else Config.TEMPERATURE

        try:
            # Check for doctor search query first.
            doctors, location_message = self._search_doctors(user_message)

            if doctors == "location_needed":
                return {
                    "response": location_message,
                    "source": "chatbot",
                    "model": "location-prompt"
                }

            if doctors:
                doctors_info = self._format_doctors(doctors)

                if self.client:
                    try:
                        if self.provider == "openrouter":
                            content = self._chat_openrouter(
                                [
                                    {"role": "system", "content": self._system_prompt()},
                                    {"role": "user", "content": self._doctor_prompt(user_message, doctors_info)},
                                ],
                                max_tokens=max_tokens,
                                temperature=0.4,
                            )
                            return {
                                "response": self._clean_response_text(content),
                                "source": "ai",
                                "model": self.openrouter_model,
                                "powered_by": "OpenRouter",
                            }

                        content = self._chat_gemini(self._doctor_prompt(user_message, doctors_info))
                        return {
                            "response": self._clean_response_text(content),
                            "source": "ai",
                            "model": "gemini-2.0-flash",
                            "powered_by": "Google Gemini",
                        }
                    except Exception as llm_error:
                        print(f"Doctor response formatting via LLM failed: {llm_error}")

                return {
                    "response": doctors_info,
                    "source": "database",
                    "model": "doctor-search"
                }

            if not self.client:
                return {
                    "response": "I am unable to reach the AI provider right now. Please try again in a moment or ask for doctor recommendations by city and specialty.",
                    "source": "error",
                    "model": None
                }

            response_text, model_name = self._chat_with_llm(
                user_message=user_message,
                max_tokens=max_tokens,
                temperature=temperature,
            )

            provider_name = "OpenRouter" if self.provider == "openrouter" else "Google Gemini"
            return {
                "response": self._clean_response_text(response_text),
                "source": "ai",
                "model": model_name,
                "powered_by": provider_name
            }

        except requests.RequestException as e:
            print(f"AI provider request failed: {e}")
            return {
                "response": "I am facing a network issue while generating your response. Please retry in a few seconds.",
                "source": "error",
                "model": None
            }
        except Exception as e:
            print(f"AI Chat error: {e}")
            return {
                "response": "I encountered an issue processing your request. Please rephrase your question or ask about symptoms, treatment guidance, or doctor recommendations.",
                "source": "error",
                "model": None
            }
    
    def get_quick_response(self, topic):
        """
        Get quick response for common topics
        
        Args:
            topic (str): Topic keyword (e.g., 'symptoms', 'prevention')
            
        Returns:
            dict: Quick response
        """
        quick_topics = {
            'symptoms': 'What are common cancer warning signs?',
            'prevention': 'How can I reduce my cancer risk?',
            'screening': 'What cancer screenings should I get?',
            'treatment': 'What are common cancer treatment options?',
            'nutrition': 'What diet is recommended during cancer treatment?',
            'support': 'Where can I find cancer support resources?'
        }
        
        query = quick_topics.get(topic.lower(), topic)
        return self.chat(query)

# Global instance
_chatbot_instance = None

def get_chatbot():
    """Get or create chatbot singleton"""
    global _chatbot_instance
    if _chatbot_instance is None:
        _chatbot_instance = AIChatbot()
    return _chatbot_instance
