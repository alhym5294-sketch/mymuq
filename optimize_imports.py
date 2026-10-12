"""
Optimize imports in properties/views.py - remove duplicates and organize
"""
import re

# Read the file
with open('properties/views.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Remove duplicate imports
seen_imports = set()
lines = content.split('\n')
optimized_lines = []

for line in lines:
    # Check if it's an import line
    if line.strip().startswith(('import ', 'from ')):
        # Remove extra whitespace
        normalized = ' '.join(line.split())
        if normalized not in seen_imports:
            seen_imports.add(normalized)
            optimized_lines.append(line)
    else:
        optimized_lines.append(line)

# Write back
with open('properties/views.py', 'w', encoding='utf-8') as f:
    f.write('\n'.join(optimized_lines))

print("Imports optimized in views.py")
