"""Convert TOSCA property and attribute names to kebab-case.

This module provides a small CLI utility that walks a set of YAML files
and converts keys in `properties` and `attributes` contexts from
snake_case (or camelCase) to kebab-case. It uses `ruamel.yaml` to load
and write YAML while preserving comments and most formatting; note that
the output may still be reformatted (indentation, explicit nulls, etc.).

Usage:
        python tools/scripts/var_names_2_kebab.py 'path/**/*.yaml'

Behavior:
- By default only keys in `properties` and `attributes` are renamed, 
  this could be adjusted in the 'should_convert_key' function to include 
  names of inputs and functions when defined but thier names would still 
  not be changed when used in functions.
- The script mutates files in-place when changes are made and prints
    converted key names to stdout.

Be cautious: run under version control or use backups on the files being processed, as this script will overwrite them.
"""

import re
import os
import sys
import glob
import argparse
from ruamel.yaml import YAML

yaml_rt = YAML(typ='rt')
yaml_rt.width = 10000
yaml_rt.preserve_quotes = True
yaml_rt.default_style = None
yaml_rt.indent(mapping=2, sequence=4, offset=2)
# make YAML null expict in the output
yaml_rt.representer.add_representer(type(None), lambda dumper, value: dumper.represent_scalar('tag:yaml.org,2002:null', 'null'))


def to_kebab(s):
    if not isinstance(s, str):
        return s
    s = s.replace('_', '-')
    s = re.sub(r'([a-z0-9])([A-Z])', r'\1-\2', s)
    return s.lower()


def get_context(key, parent_context):
    if parent_context == 'root':
        if key in ['tosca_definitions_version', 'imports', 'node_types', 'relationship_types', 'capability_types', 'interface_types', 'data_types', 'policy_types', 'group_types', 'artifact_types', 'service_template']:
            return key
        return 'other'

    if parent_context == 'service_template':
        if key in ['inputs', 'node_templates', 'relationship_templates', 'groups', 'policies', 'outputs', 'workflows', 'substitution_mappings']:
            return key
        return 'other'

    if parent_context in ['node_types', 'relationship_types', 'capability_types', 'interface_types', 'data_types', 'policy_types', 'group_types', 'artifact_types']:
        return 'type_definition'

    if parent_context == 'type_definition':
        if key in ['properties', 'attributes', 'capabilities', 'requirements', 'interfaces', 'artifacts']:
            return key
        return 'other'

    if parent_context in ['node_templates', 'relationship_templates', 'groups', 'policies']:
        return 'template_names'

    if parent_context == 'template_names':
        if key in ['properties', 'attributes', 'capabilities', 'requirements', 'interfaces', 'artifacts']:
            return key
        return 'template_item'

    if parent_context == 'template_item':
        if key in ['properties', 'attributes', 'capabilities', 'requirements', 'interfaces', 'artifacts']:
            return key
        return 'other'

    if parent_context in ['properties', 'attributes', 'inputs', 'outputs']:
        return 'named_items'

    if parent_context == 'named_items':
        return 'item_definition'

    if parent_context in ['capabilities', 'requirements']:
        return 'named_list'

    if parent_context == 'named_list':
        return 'named_item'

    if parent_context == 'named_item':
        return 'item_definition'

    return 'other'


def should_convert_key(k, context):
    # Uncomment the following line to rename inputs and outputs in definitions but they will not be converted where called in functions.
    # return context in ['properties','attributes','inputs','outputs']
    return context in ['properties','attributes']


def convert_keys(data, context, file_path):
    converted = False
    if isinstance(data, dict):
        for k in list(data.keys()):
            new_k = k
            if should_convert_key(k, context):
                new_k = to_kebab(k)
                if new_k != k:
                    if hasattr(data, 'insert'):
                        index = list(data.keys()).index(k)
                        value = data.pop(k)
                        data.insert(index, new_k, value)
                    else:
                        value = data.pop(k)
                        data[new_k] = value
                    print(f"In {file_path}, converting '{k}' to '{new_k}' in context '{context}'")
                    converted = True
                    k = new_k
            next_context = get_context(k, context)
            child_result = convert_keys(data[k], next_context, file_path)
            if isinstance(child_result, tuple):
                if child_result[1]:
                    converted = True
        return data, converted

    if isinstance(data, list):
        for item in data:
            next_context = get_context(None, context) if context in ['capabilities', 'requirements'] else context
            child_result = convert_keys(item, next_context, file_path)
            if isinstance(child_result, tuple):
                if child_result[1]:
                    converted = True
        return data, converted

    return data, converted


def process_file(file_path):
    print(f"Processing file {file_path}")
    try:
        with open(file_path, 'r') as f:
            root = yaml_rt.load(f)
        root, any_converted = convert_keys(root, 'root', file_path)
        if any_converted:
            with open(file_path, 'w') as f:
                yaml_rt.dump(root, f)
            print(f"Done processing {file_path}")
        else:
            print(f"Skipped {file_path} - no changes needed")
    except Exception as e:
        print(f"Error processing {file_path}: {e}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Converts property and attribute names in TOSCA YAML files to kebab-case. A side effect is that output is formatted by python ruamel e.g. indentation and whitespaces are prettified and nulls are made explicit.")
    parser.add_argument('pattern', help='File or glob pattern to process')
    args = parser.parse_args()

    candidates = glob.glob(args.pattern, recursive=True)
    if not candidates:
        print(f"No files found matching: {args.pattern}")
        sys.exit(1)

    for file_path in candidates:
        if os.path.isfile(file_path):
            if file_path.endswith(('.yaml', '.yml')):
                process_file(file_path)
