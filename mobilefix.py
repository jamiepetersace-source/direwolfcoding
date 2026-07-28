from bs4 import BeautifulSoup
from pathlib import Path

def make_mobile_friendly_and_update(file_path: Path, layout_changes: dict):
    """
    Adds mobile responsiveness and applies your custom layout changes to an existing HTML file.
    """
    html_content = file_path.read_text(encoding="utf-8")
    soup = BeautifulSoup(html_content, "html.parser")

    # 1. Ensure mobile viewport meta tag exists
    if not soup.find("meta", attrs={"name": "viewport"}):
        meta_viewport = soup.new_tag("meta")
        meta_viewport.attrs["name"] = "viewport"
        meta_viewport.attrs["content"] = "width=device-width, initial-scale=1.0"
        if soup.head:
            soup.head.append(meta_viewport)

    # 2. Ensure responsive CSS framework (Tailwind) is included
    if not soup.find("script", src="https://cdn.tailwindcss.com"):
        tailwind_script = soup.new_tag("script")
        tailwind_script.attrs["src"] = "https://cdn.tailwindcss.com"
        if soup.head:
            soup.head.append(tailwind_script)

    # 3. Apply your custom structural/layout changes
    for target_tag, modification in layout_changes.items():
        for el in soup.find_all(target_tag):
            existing_class = el.get("class", [])
            if isinstance(existing_class, str):
                existing_class = existing_class.split()

            for c in modification.get("add_classes", []):
                if c not in existing_class:
                    existing_class.append(c)

            el["class"] = existing_class

    # Save changes back to the file
    file_path.write_text(str(soup), encoding="utf-8")
    print(f"Updated and mobile-optimized: {file_path.name}")

if __name__ == "__main__":
    # CHANGE THIS to the folder that holds all your rebuilt site HTML files
    root_folder = Path("sites")

    changes = {
        "img": {"add_classes": ["max-w-full", "h-auto"]},
        "div": {"add_classes": ["px-4"]},
    }

    html_files = list(root_folder.rglob("*.html"))
    print(f"Found {len(html_files)} HTML files.")

    for html_file in html_files:
        try:
            make_mobile_friendly_and_update(html_file, changes)
        except Exception as e:
            print(f"FAILED on {html_file.name}: {e}")

    print("Done. All files processed.")