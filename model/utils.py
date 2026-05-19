import ast

def extract_names(text, job=None):
    items = ast.literal_eval(text)
    if job:
        return [item['name'] for item in items if item.get('job') == job]
    return [item['name'] for item in items]
