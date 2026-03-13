import os
from llm_client import OpenRouterClient

llm_client = OpenRouterClient()

GROUND_TRUTH_SCHEMA = {
    "construction": {
        "required": ["taxa", "traits", "character_matrix"],
    },
    "interpretation": {
        "required": ["taxa", "tree_newick", "statements"],
    }
}

def validate_ground_truth(json_data, task_mode):
    """
    Validate extracted JSON matches expected schema
    """
    if not task_mode or task_mode.lower() not in GROUND_TRUTH_SCHEMA:
        return False, "Invalid task_mode"

    schema = GROUND_TRUTH_SCHEMA[task_mode.lower()]
    data_structure = json_data.get('data_structure', {})

    # Basic validation - check for required fields based on mode
    if task_mode.lower() == 'construction':
        data = data_structure.get('data', {})
        if 'character_matrix' not in data:
            return False, "Missing character_matrix in construction mode"
    elif task_mode.lower() == 'interpretation':
        data = data_structure.get('data', {})
        if 'newick' not in data:
            return False, "Missing newick tree in interpretation mode"

    return True, "Valid"

def process_image(image_path):
    """
    Process uploaded exam image through OCR pipeline
    Returns extracted data dict with validation status
    """
    if not os.path.exists(image_path):
        return {"error": f"Image file not found: {image_path}"}

    # Call LLM for OCR extraction
    extracted_data = llm_client.extract_ocr(image_path)

    if isinstance(extracted_data, dict) and 'error' in extracted_data:
        return extracted_data

    # Validate schema
    task_mode = extracted_data.get('task_mode', '').upper()
    is_valid, validation_msg = validate_ground_truth(extracted_data, task_mode)

    return {
        'thai_text': extracted_data.get('thai_text', ''),
        'english_text': extracted_data.get('english_text', ''),
        'task_mode': task_mode,
        'data_structure': extracted_data.get('data_structure', {}),
        'statements': extracted_data.get('statements', []),
        'is_valid': is_valid,
        'validation_message': validation_msg,
        'raw_data': extracted_data
    }

def batch_process_images(image_paths):
    """
    Process multiple images in batch
    Returns list of processed results
    """
    results = []
    for image_path in image_paths:
        result = process_image(image_path)
        result['image_path'] = image_path.replace('\\', '/')
        results.append(result)
    return results
