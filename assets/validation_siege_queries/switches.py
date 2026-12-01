"""Private subsystem switches. Each experiment disables just its named responsibility."""
import re

def instrument(source, class_name, method, statement):
    classes = list(re.finditer(r'(?im)^\s*(?:mixin\s+)?class\s+(\w+)\b', source))
    for index, cls in enumerate(classes):
        if cls[1] != class_name:
            continue
        end = classes[index+1].start() if index+1 < len(classes) else len(source)
        region = source[cls.end():end]
        signature = re.compile(r'(?m)^[ \t]*(?:(?:static|override|virtual|action|play|clearscope|final|private|protected|ui)\s+)*\w+\s+' + re.escape(method) + r'\s*\([^;{}]*?\)\s*(?:const\s*)?\{')
        matches = list(signature.finditer(region))
        if len(matches) != 1:
            raise ValueError(f'{class_name}.{method}: found {len(matches)} definitions')
        at = cls.end() + matches[0].end()
        return source[:at] + '\n        ' + statement + '\n' + source[at:]
    raise ValueError(f'Unknown class {class_name}')
