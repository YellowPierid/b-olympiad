import requests
import json
import base64
from config import Config
from prompts import (
    OCR_EXTRACTION_PROMPT,
    REASONING_ENGINE_PROMPT,
    TREE_PARSING_PROMPT,
    POPGEN_INTERLEAVING_PROMPT,
    DRILL_GENERATOR_PROMPT
)

class OpenRouterClient:
    def __init__(self):
        self.api_key = Config.OPENROUTER_API_KEY
        self.base_url = Config.OPENROUTER_BASE_URL
        self.models = Config.OPENROUTER_MODELS

    def _call_api(self, model_key, messages, max_tokens=4000, temperature=0.7):
        """
        Generic API call to OpenRouter
        """
        if not self.api_key:
            return {"error": "OpenRouter API key not configured"}

        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json',
            'HTTP-Referer': 'http://localhost:5000',
            'X-Title': 'Phylogeny Blindspot Weaver'
        }

        payload = {
            'model': self.models[model_key],
            'messages': messages,
            'max_tokens': max_tokens,
            'temperature': temperature
        }

        try:
            response = requests.post(
                self.base_url,
                headers=headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            result = response.json()
            return result['choices'][0]['message']['content']
        except requests.exceptions.Timeout:
            return {"error": "LLM request timed out"}
        except requests.exceptions.RequestException as e:
            return {"error": f"LLM API error: {str(e)}"}
        except (KeyError, json.JSONDecodeError) as e:
            return {"error": f"Failed to parse LLM response: {str(e)}"}

    def extract_ocr(self, image_path):
        """
        Extract phylogenetic data from exam image using vision model
        """
        try:
            with open(image_path, 'rb') as img_file:
                image_data = base64.b64encode(img_file.read()).decode('utf-8')
        except Exception as e:
            return {"error": f"Failed to read image: {str(e)}"}

        messages = [
            {
                'role': 'user',
                'content': [
                    {
                        'type': 'text',
                        'text': OCR_EXTRACTION_PROMPT
                    },
                    {
                        'type': 'image_url',
                        'image_url': {
                            'url': f'data:image/jpeg;base64,{image_data}'
                        }
                    }
                ]
            }
        ]

        response = self._call_api('ocr', messages, max_tokens=2000, temperature=0.3)

        if isinstance(response, dict) and 'error' in response:
            return response

        try:
            # Try to parse JSON from response
            # Remove markdown code blocks if present
            cleaned = response.strip()
            if cleaned.startswith('```'):
                cleaned = cleaned.split('```')[1]
                if cleaned.startswith('json'):
                    cleaned = cleaned[4:]
            cleaned = cleaned.strip()

            parsed = json.loads(cleaned)
            return parsed
        except json.JSONDecodeError as e:
            return {"error": f"Failed to parse OCR JSON response: {str(e)}", "raw_response": response}

    def parse_tree_description(self, user_reasoning):
        """
        Parse student's natural language reasoning into structured tree data
        """
        prompt = TREE_PARSING_PROMPT.format(user_reasoning=user_reasoning)

        messages = [
            {'role': 'system', 'content': 'You are a phylogenetic tree parser.'},
            {'role': 'user', 'content': prompt}
        ]

        response = self._call_api('parsing', messages, max_tokens=1500, temperature=0.3)

        if isinstance(response, dict) and 'error' in response:
            return response

        try:
            cleaned = response.strip()
            if cleaned.startswith('```'):
                cleaned = cleaned.split('```')[1]
                if cleaned.startswith('json'):
                    cleaned = cleaned[4:]
            cleaned = cleaned.strip()

            parsed = json.loads(cleaned)
            return parsed
        except json.JSONDecodeError as e:
            return {"error": f"Failed to parse tree structure: {str(e)}", "raw_response": response}

    def grade_submission(self, mode, ground_truth, user_attempt):
        """
        Grade student submission and identify error category
        """
        prompt = REASONING_ENGINE_PROMPT.format(
            mode=mode,
            ground_truth=json.dumps(ground_truth, indent=2),
            user_attempt=json.dumps(user_attempt, indent=2)
        )

        messages = [
            {'role': 'system', 'content': 'You are an expert phylogenetic evaluator.'},
            {'role': 'user', 'content': prompt}
        ]

        response = self._call_api('grading', messages, max_tokens=2000, temperature=0.5)

        if isinstance(response, dict) and 'error' in response:
            return response

        try:
            cleaned = response.strip()
            if cleaned.startswith('```'):
                cleaned = cleaned.split('```')[1]
                if cleaned.startswith('json'):
                    cleaned = cleaned[4:]
            cleaned = cleaned.strip()

            parsed = json.loads(cleaned)
            return parsed
        except json.JSONDecodeError as e:
            return {"error": f"Failed to parse grading response: {str(e)}", "raw_response": response}

    def generate_popgen_question(self, error_category, tree_context):
        """
        Generate population genetics interleaving question
        """
        prompt = POPGEN_INTERLEAVING_PROMPT.format(
            error_category=error_category,
            tree_context=json.dumps(tree_context, indent=2)
        )

        messages = [
            {'role': 'system', 'content': 'You are a biology olympiad coach.'},
            {'role': 'user', 'content': prompt}
        ]

        response = self._call_api('grading', messages, max_tokens=500, temperature=0.7)

        if isinstance(response, dict) and 'error' in response:
            return response

        return response.strip()

    def generate_drill(self, error_category, cohort_stat, past_topics, retrieved_papers=None):
        """
        Generate personalized drill problem
        """
        if retrieved_papers:
            ref_text = "\n\n".join([
                f"--- Question {i+1} ---\n{p.translated_english_text}\nCorrect answer: {json.dumps(p.ground_truth_json)}"
                for i, p in enumerate(retrieved_papers)
            ])
        else:
            ref_text = "No reference questions available."

        prompt = DRILL_GENERATOR_PROMPT.format(
            error_category=error_category,
            benchmark_stat=cohort_stat,
            past_paper_topics=json.dumps(past_topics),
            reference_questions=ref_text
        )

        messages = [
            {'role': 'system', 'content': 'You are a master biology olympiad coach.'},
            {'role': 'user', 'content': prompt}
        ]

        response = self._call_api('grading', messages, max_tokens=3000, temperature=0.8)

        if isinstance(response, dict) and 'error' in response:
            return response

        try:
            cleaned = response.strip()
            if cleaned.startswith('```'):
                cleaned = cleaned.split('```')[1]
                if cleaned.startswith('json'):
                    cleaned = cleaned[4:]
            cleaned = cleaned.strip()

            parsed = json.loads(cleaned)
            return parsed
        except json.JSONDecodeError as e:
            return {"error": f"Failed to parse drill response: {str(e)}", "raw_response": response}
