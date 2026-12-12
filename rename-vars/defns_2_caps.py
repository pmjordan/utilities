"""Convert TOSCA class names to UPPER case.

This module provides a small CLI utility that walks a set of YAML files
and converts names of user defined classes to upper case, both when they
 are defined and when they are referenced.
It uses `ruamel.yaml` to load
and write YAML while preserving comments and most formatting; note that
the output may still be reformatted (indentation, explicit nulls, etc.).

Usage:
        python tools/scripts/defns_2_caps.py 'path/**/*.yaml'

Behavior:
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


def to_upper(s):
    if not isinstance(s, str):
        return s
    # check for camel case
    if re.search(r'[a-z][A-Z]', s):
        # convert to kebab case
        s = re.sub(r'([a-z])([A-Z])', r'\1_\2', s)
    return s.upper()


def get_context(key, parent_context):
    unsupported = ['substitution_mappings','workflows']
    if (key in unsupported) or (parent_context in unsupported):
        error_msg = f"WARNING: {parent_context} not supported by this script.  Found in file {file_path}"
        print(error_msg)

    if parent_context == 'root':
        if key in ['tosca_definitions_version', 'repositories','imports', 'node_types', 'relationship_types', 'capability_types', 'interface_types', 'data_types', 'policy_types', 'group_types', 'artifact_types', 'functions','service_template']:
            return key
        return 'other'

    if parent_context == 'service_template':
        if key in ['inputs', 'node_templates', 'relationship_templates', 'groups', 'policies', 'outputs', 'workflows']:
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

    if parent_context in ['capabilities', 'requirements', 'interfaces', 'artifacts']:
        return 'named_list'

    if parent_context == 'named_list':
        return 'named_item'

    if parent_context == 'named_item':
        return 'item_definition'

    return 'other'


def should_convert_key(k, context):
    return context in ['node_types', 'relationship_types', 'capability_types',
                    'interface_types', 'data_types', 'policy_types', 'group_types', 
                    'artifact_types', 'functions', 'workflows', 
                    'functions', 'node_templates', 'relationship_templates', 'policies']

def should_convert_value(k, context):
    if context in ['node_templates', 'relationship_templates', 'groups', 'policies','named_list']: 
        return True
    if context in ['named_list'] and k in ['type', 'derived_from']: 
        return True
    if context in ['named_item'] and k in ['relationship','capability']:
        return True
    if context in ['template_names', 'template_name', 'interface_names'] and k in ['type']:
        return True
#TODO if key is type in tmplate name then convert. need to pass the parent context here as well so that we can convert keys in named lists where the parent is req or caps
    return False

def convert_keys(data, context, file_path):
    converted = False
    if isinstance(data, dict):
        for k in list(data.keys()):
            new_k = k
            if should_convert_key(k, context):
                new_k = to_upper(k)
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
            # now see if the value in this context needs converting
            # get the value 
            if isinstance(data, dict):
                v = data[k]
                # only convert single strings
                if isinstance(v, str):
                    if should_convert_value(k, context):
                        new_v = to_upper(v)
                        if new_v != v:
                            data[k] = new_v
                            print(f"In {file_path}, converting value '{v}' to '{new_v}' for key '{k}' in context '{context}'")
                            converted = True
                next_context = get_context(k, context)
                child_result = convert_keys(data[k], next_context, file_path)
                if isinstance(child_result, tuple):
                    if child_result[1]:
                        converted = True
            if isinstance(data,list):
                print (f"not yet handled")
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
            # now see if the value in this context needs converting
            v = item
            if isinstance(v, str):
                if should_convert_value(v, context):
                    new_v = to_upper(v)
                    if new_v != v:
                        data[k] = new_v
                        print(f"In {file_path}, converting value '{v}' to '{new_v}' for key '{k}' in context '{context}'")
                        converted = True
     
        return data, converted

    return data, converted

def process_file(file_path, output_path=None):
    print(f"Processing file {file_path}")
    try:
        with open(file_path, 'r') as f:
            root = yaml_rt.load(f)
        root, any_converted = convert_keys(root, 'root', file_path)
        if any_converted:
            output_path = output_path if output_path else file_path
            with open(output_path, 'w') as f:
                yaml_rt.dump(root, f)
            print(f"Done processing {file_path}")
        else:
            print(f"Skipped {file_path} - no changes needed")
    except Exception as e:
        print(f"Error processing {file_path}: {e}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Converts class names in TOSCA YAML files to upper case. A side effect is that output is formatted by python ruamel e.g. indentation and whitespaces are prettified and nulls are made explicit.")
    parser.add_argument('pattern', help='File or glob pattern to process')
    parser.add_argument('--output', '-o', help='Output file or directory (optional, defaults to in-place)', default=None)
    args = parser.parse_args()

    candidates = glob.glob(args.pattern, recursive=True)
    if not candidates:
        print(f"No files found matching: {args.pattern}")
        sys.exit(1)

    for file_path in candidates:
        if os.path.isfile(file_path):
            if file_path.endswith(('.yaml', '.yml')):
                output_path = None
                if args.output:
                    if os.path.isdir(args.output):
                        output_path = os.path.join(args.output, os.path.basename(file_path))
                    else:
                        output_path = args.output
                process_file(file_path, output_path)
