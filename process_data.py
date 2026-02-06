import json
import os
from urllib.parse import urlparse
from anytree import Node, RenderTree, AsciiStyle

OUTPUT_DIR = 'output'
FINAL_REPORT = 'output/final_tree_structure.json'
TREE_TEXT_REPORT = 'output/final_tree_view.txt'

def build_anytree(name, data_dict, parent=None):
    root = Node(name, parent=parent)
    
    # Sort keys for consistent output, ignoring _metadata for sorting but using it for display if needed
    keys = sorted([k for k in data_dict.keys() if k != '_metadata'])
    
    for key in keys:
        build_anytree(key, data_dict[key], parent=root)
        
    return root

def build_tree(urls):
    tree = {}
    for url_data in urls:
        url = url_data.get('url')
        if not url:
            continue
        
        parsed = urlparse(url)
        path = parsed.path.strip('/')
        parts = path.split('/')
        
        current_level = tree
        for part in parts:
            if not part:
                continue
            if part not in current_level:
                current_level[part] = {}
            current_level = current_level[part]
        
        # Mark leaf with a special key or just leave it as empty dict if it has no children
        # We can also store metadata at the node if we change structure to be more object-oriented
        # For now, simple nested dicts structure.
        current_level['_metadata'] = {
            'url': url,
            'title': url_data.get('title')
        }
        
    return tree

def main():
    final_data = {}
    
    if not os.path.exists(OUTPUT_DIR):
        print("No output directory found.")
        return

    for filename in os.listdir(OUTPUT_DIR):
        if filename.endswith('_urls.json'):
            site_key = filename.replace('_urls.json', '')
            filepath = os.path.join(OUTPUT_DIR, filename)
            
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                
            # Attempt to fix broken JSON if interrupted
            if not content.endswith(']'):
                # Remove trailing comma if present
                if content.endswith(','):
                    content = content[:-1]
                content += ']'
            
            try:
                data = json.loads(content)
                print(f"Processing {site_key}: {len(data)} URLs")
                site_tree = build_tree(data)
                final_data[site_key] = site_tree
                
                # Save individual tree file as requested
                individual_tree_file = os.path.join(OUTPUT_DIR, f'{site_key}_tree.json')
                with open(individual_tree_file, 'w', encoding='utf-8') as tf:
                    json.dump(site_tree, tf, indent=4)
                    
            except json.JSONDecodeError as e:
                print(f"Error reading {filename}: {e}")
                # Try line by line fallback if it's really messy
                try:
                    # heuristic: extract objects
                    corrected = '[' + content.replace('[', '', 1) 
                    if not corrected.endswith(']'): corrected += ']'
                    data = json.loads(corrected)
                    site_tree = build_tree(data)
                    final_data[site_key] = site_tree
                except:
                    pass
    
    with open(FINAL_REPORT, 'w', encoding='utf-8') as f:
        json.dump(final_data, f, indent=4)
    
    print(f"Tree structure saved to {FINAL_REPORT}")

    # Generate Text Tree
    print("Generating text visualization...")
    with open(TREE_TEXT_REPORT, 'w', encoding='utf-8') as f:
        for site, data in final_data.items():
            f.write(f"\n{'='*20}\n{site.upper()}\n{'='*20}\n")
            try:
                # Root node for the site
                root = build_anytree(site, data)
                for pre, fill, node in RenderTree(root, style=AsciiStyle()):
                    f.write(f"{pre}{node.name}\n")
            except Exception as e:
                f.write(f"Error visualizing {site}: {e}\n")
    
    print(f"Text tree saved to {TREE_TEXT_REPORT}")

if __name__ == "__main__":
    main()
