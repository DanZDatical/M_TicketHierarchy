"""
Fix Version mismatch detection.
Checks each hierarchy item for the selected Fix Version and marks mismatches.
"""


def has_fix_version(issue_info, target_version):
    """Check whether an issue's Fix Version field contains the specified version.

    Handles the field being a list (multi-value), a single value, null, or empty.

    Args:
        issue_info: Dict with 'fix_versions' key (list of version name strings)
        target_version: The version name string to check for

    Returns:
        True if the target_version is found, False otherwise
    """
    versions = issue_info.get('fix_versions')
    if not versions:
        return False
    if isinstance(versions, list):
        return target_version in versions
    return str(versions) == target_version


def check_hierarchy_versions(hierarchy_data, target_version):
    """Walk the hierarchy and annotate each item with a version_missing flag.

    Modifies hierarchy_data in-place, adding 'version_missing': True/False
    to each Initiative, Parent Epic, and Work Epic info dict.

    Args:
        hierarchy_data: Nested hierarchy dict from build_hierarchy()
        target_version: The selected Fix Version to check for
    """
    for init_key, init_node in hierarchy_data.items():
        init_info = init_node['info']
        # Skip synthetic unlinked buckets
        if init_key.startswith('_'):
            init_info['version_missing'] = False
        else:
            init_info['version_missing'] = not has_fix_version(init_info, target_version)

        for pe_key, pe_node in init_node.get('parent_epics', {}).items():
            pe_info = pe_node['info']
            if pe_key.startswith('_'):
                pe_info['version_missing'] = False
            else:
                pe_info['version_missing'] = not has_fix_version(pe_info, target_version)

            for we_key, we_node in pe_node.get('work_epics', {}).items():
                we_info = we_node['info']
                if we_key.startswith('_'):
                    we_info['version_missing'] = False
                else:
                    we_info['version_missing'] = not has_fix_version(we_info, target_version)
