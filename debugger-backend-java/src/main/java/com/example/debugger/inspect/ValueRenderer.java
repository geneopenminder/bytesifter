package com.example.debugger.inspect;

import com.sun.jdi.ArrayReference;
import com.sun.jdi.Field;
import com.sun.jdi.ObjectReference;
import com.sun.jdi.StringReference;
import com.sun.jdi.Type;
import com.sun.jdi.Value;
import java.util.LinkedHashMap;
import java.util.Map;

public final class ValueRenderer {
    public Map<String, Object> render(Value value) {
        Map<String, Object> result = new LinkedHashMap<>();
        if (value == null) {
            result.put("kind", "null");
            result.put("value", "null");
            return result;
        }

        Type type = safeType(value);
        result.put("kind", type == null ? value.getClass().getSimpleName() : type.name());
        result.put("value", renderToString(value));
        return result;
    }

    private Type safeType(Value value) {
        return value.type();
    }

    private String renderToString(Value value) {
        if (value == null) {
            return "null";
        }
        if (value instanceof StringReference stringReference) {
            return stringReference.value();
        }
        if (value instanceof ArrayReference arrayReference) {
            return "Array[length=" + arrayReference.length() + "]";
        }
        if (value instanceof ObjectReference objectReference) {
            Field summaryField = objectReference.referenceType().fieldByName("id");
            if (summaryField != null) {
                Value fieldValue = objectReference.getValue(summaryField);
                return objectReference.referenceType().name() + "{id=" + renderToString(fieldValue) + "}";
            }
            return objectReference.referenceType().name() + "@" + objectReference.uniqueID();
        }
        return value.toString();
    }
}
