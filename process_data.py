import json
import os
from urllib.parse import urlparse
from anytree import Node, RenderTree, AsciiStyle

OUTPUT_DIR = 'output'
FINAL_REPORT = 'output/final_tree_structure.json'
TREE_TEXT_REPORT = 'output/final_tree_view.txt'
HTML_REPORT = 'output/tree_view.html'

def generate_html_report(final_data):
    """Generates a self-contained HTML file with interactive tree visualization."""
    
    html_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Water Utility Crawler - Site Map</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f4f4f9; color: #333; padding: 20px; }
        h1 { color: #2c3e50; text-align: center; }
        .tree-container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        ul { list-style-type: none; padding-left: 20px; }
        li { margin: 5px 0; }
        .caret { cursor: pointer; user-select: none; font-weight: bold; color: #2980b9; }
        .caret::before { content: "▶"; color: #7f8c8d; display: inline-block; margin-right: 6px; transition: transform 0.2s; font-size: 0.8em; }
        .caret-down::before { transform: rotate(90deg); }
        .nested { display: none; }
        .active { display: block; }
        .leaf { color: #27ae60; text-decoration: none; transition: color 0.2s; }
        .leaf:hover { color: #2ecc71; text-decoration: underline; }
        .meta-info { font-size: 0.85em; color: #7f8c8d; margin-left: 10px; font-style: italic; }
        .domain-header { font-size: 1.2em; border-bottom: 2px solid #ecf0f1; padding-bottom: 5px; margin-top: 20px; color: #e67e22; }
    </style>
</head>
<body>
    <h1>Water Utility Site Map Explorer</h1>
    <div class="tree-container" id="tree-root">
        <!-- Tree content will be injected here -->
    </div>

    <script>
        const treeData = TREE_DATA_PLACEHOLDER;

        function createTree(container, data) {
            const ul = document.createElement('ul');
            
            // Sort keys to look nice
            const keys = Object.keys(data).sort();
            
            keys.forEach(key => {
                if (key === '_metadata') return; // Skip metadata in the list logic for now
                
                const li = document.createElement('li');
                const val = data[key];
                const hasChildren = Object.keys(val).some(k => k !== '_metadata');
                
                if (hasChildren) {
                    const span = document.createElement('span');
                    span.className = 'caret';
                    span.textContent = key;
                    
                    // Add count or metadata title if available
                    if (val._metadata && val._metadata.title) {
                         const meta = document.createElement('span');
                         meta.className = 'meta-info';
                         meta.textContent = `(${val._metadata.title.trim()})`;
                         span.appendChild(meta);
                    }
                    
                    li.appendChild(span);
                    
                    const nestedUl = createTree(document.createElement('div'), val);
                    nestedUl.className = 'nested';
                    li.appendChild(nestedUl);
                    
                    span.addEventListener('click', function() {
                        this.parentElement.querySelector('.nested').classList.toggle('active');
                        this.classList.toggle('caret-down');
                    });
                    
                } else {
                    // It's a leaf file/page
                    const a = document.createElement('a');
                    a.textContent = key;
                    a.className = 'leaf';
                    if (val._metadata && val._metadata.url) {
                        a.href = val._metadata.url;
                        a.target = "_blank";
                    }
                    
                    if (val._metadata && val._metadata.title) {
                         const meta = document.createElement('span');
                         meta.className = 'meta-info';
                         meta.textContent = ` - ${val._metadata.title.trim()}`;
                         a.appendChild(meta);
                    }
                    
                    li.appendChild(a);
                }
                
                ul.appendChild(li);
            });
            
            // If this level has metadata but no children keys (unlikely with this logic but possible), handle it
            container.appendChild(ul);
            return ul;
        }

        const rootContainer = document.getElementById('tree-root');
        
        // Handle top level domains
        Object.keys(treeData).forEach(domain => {
            const domainHeader = document.createElement('div');
            domainHeader.className = 'domain-header caret';
            domainHeader.textContent = domain.toUpperCase().replace('_', ' ');
            rootContainer.appendChild(domainHeader);
            
            const domainTree = createTree(document.createElement('div'), treeData[domain]);
            domainTree.className = 'nested';
            rootContainer.appendChild(domainTree);
            
             domainHeader.addEventListener('click', function() {
                this.nextElementSibling.classList.toggle('active');
                this.classList.toggle('caret-down');
            });
        });

    </script>
</body>
</html>
    """
    
    # Inject JSON data into the template
    json_str = json.dumps(final_data)
    html_content = html_template.replace('TREE_DATA_PLACEHOLDER', json_str)
    
    with open(HTML_REPORT, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"HTML Interactive Tree saved to {HTML_REPORT}")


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

    # Generate HTML Report
    generate_html_report(final_data)

if __name__ == "__main__":
    main()
