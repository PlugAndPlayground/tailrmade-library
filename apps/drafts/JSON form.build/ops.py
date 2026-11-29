"""Writes ops.json for "JSON form": drop or paste any JSON, edit it as a form,
download it again. One UI template is the field for every value.

Replaces the Settings form drafts (v1 to v3): same form, plus a file drop,
left labels that line up, and a download.

Run: python3 ops.py > ops.json
"""
import json
import sys

SAMPLE = {
    "name": "Harbour Café",
    "open": True,
    "tables": 14,
    "kitchen": {
        "head chef": "Ana",
        "late orders": False,
        "max wait minutes": 25,
    },
    "booking": {
        "online": True,
        "deposit": 10,
        "reminders": {"email": True, "sms": False, "hours before": 24},
    },
}
SAMPLE_TEXT = json.dumps(SAMPLE, indent=2, ensure_ascii=False)

ops = []


def op(tool, **inp):
    ops.append({"tool": tool, "input": inp})


def node(nid, kind, name, comment=None):
    op("add_node", node_type=kind, node_id=nid)
    op("set_node_name", node_id=nid, name=name)
    if comment:
        op("set_node_comment", node_id=nid, comment=comment)


def val(nid, socket, value):
    op("set_socket_value", node_id=nid, socket_name=socket, value=value)


def link(a, out, b, inp):
    op("connect_sockets", from_node=a, from_socket=out, to_node=b, to_socket=inp)


N = {i: f"ai-node-{i}" for i in range(1, 40)}
START, THEME, SOURCE = N[1], N[2], N[3]
TPL, BODY, HEAD, TEXT, NUM, FLAG, EMPTY, KIND, PICK = (N[i] for i in range(4, 13))
FORM, RESET, FORMAT, RESULT, PAGE = (N[i] for i in range(13, 18))
SRC_KIND, ONLY_JSON, PROBLEM, PROBLEM_TEXT = (N[i] for i in range(18, 22))
DROP, EXAMPLE, LATEST, FILE_NAME, SAVE, DOWNLOAD, READ = (N[i] for i in range(22, 29))

# 1. Start here and theme
node(START, "CONSTANT_String", "Start here")
val(START, "String",
    "JSON form: drop or paste any JSON, edit it as a form, download it again.\n"
    "1 takes the JSON: a dropped .json file fills the text box, and you can "
    "paste or type there too. 2 is the JSON field template, one field for any "
    "value: a text field, number field or checkbox to suit the value, or a "
    "heading for a nested group. 3 repeats it for every value at every depth "
    "and hands back the edited JSON. 4 shows that JSON and downloads it.")
node(THEME, "theme", "App theme",
     "Keeps the app's saved theme. Pick a preset and mode here to restyle the page.")

# 1. The JSON: a dropped file or pasted text
node(EXAMPLE, "CONSTANT_String", "Example JSON")
val(EXAMPLE, "String", SAMPLE_TEXT)
node(DROP, "FileDropzone", "Drop a JSON file")
val(DROP, "Allowed file types", ["json"])
# its paste button only takes images; JSON is pasted into the text box
val(DROP, "Show paste from clipboard button", False)
val(DROP, "Label", "Drop a .json file here, or click to pick one")
node(LATEST, "CustomFunction", "Use the latest file",
     "The dropzone keeps every file dropped, so the newest one wins. Before "
     "any drop, the example shows. Valid JSON is re-indented to read well.")
val(LATEST, "Code",
    "(files, example) => {\n"
    "  const dropped = files && files.length > 0;\n"
    "  const latest = dropped ? files[files.length - 1] : example;\n"
    "  // the example arrives already parsed, a dropped file as text\n"
    "  const text = typeof latest === 'string' ? latest : JSON.stringify(latest);\n"
    "  // the comment line keeps this text, so the box shows it indented;\n"
    "  // as bare JSON it would come back parsed and squeezed onto one line\n"
    "  const note = dropped\n"
    "    ? '// From the file you dropped. Edit it here or in the form.'\n"
    "    : '// An example. Drop a .json file, or paste over this.';\n"
    "  try {\n"
    "    return note + '\\n' + JSON.stringify(JSON.parse(text), null, 2);\n"
    "  } catch (e) {\n"
    "    return text; // broken JSON still shows, with the message below\n"
    "  }\n"
    "}")
link(DROP, "Filedata", LATEST, "files")
link(EXAMPLE, "String", LATEST, "example")

node(SOURCE, "WidgetTextField", "JSON text")
val(SOURCE, "Label", "Paste JSON")
val(SOURCE, "Multiline", True)
val(SOURCE, "Rows", 8)
val(SOURCE, "Placeholder", "Paste a JSON object")
link(LATEST, "OutData", SOURCE, "Initial Value")

node(READ, "CustomFunction", "Read the JSON",
     "Skips whole lines that start with //, so commented settings files load "
     "too. A // inside a value, as in a link, stays.")
val(READ, "Code",
    "(text) => {\n"
    "  if (typeof text !== 'string') return text; // plain JSON arrives parsed\n"
    "  const lines = text.split('\\n').filter((l) => !l.trim().startsWith('//'));\n"
    "  try {\n"
    "    return JSON.parse(lines.join('\\n'));\n"
    "  } catch (e) {\n"
    "    return text; // stays text, which shows the message below\n"
    "  }\n"
    "}")
link(SOURCE, "Out", READ, "text")

# 1. Only a JSON object or list reaches the form; anything else gets a message
node(SRC_KIND, "TypeOf", "Is it JSON")
link(READ, "OutData", SRC_KIND, "Value")
node(ONLY_JSON, "SelectByKey", "Only a JSON object or list",
     "Text that isn't JSON yet arrives as a String, and would otherwise show "
     "as a single row. Default stays empty, which empties the form.")
val(ONLY_JSON, "Cases", "JSON, Array")
link(SRC_KIND, "Type", ONLY_JSON, "Key")
link(READ, "OutData", ONLY_JSON, "JSON")
link(READ, "OutData", ONLY_JSON, "Array")
node(PROBLEM, "SelectByKey", "Explain bad JSON")
val(PROBLEM, "Cases", "JSON, Array")
val(PROBLEM, "JSON", "\u00a0")
val(PROBLEM, "Array", "\u00a0")
val(PROBLEM, "Default", "That isn't a JSON object yet. Check the quotes, commas and braces.")
link(SRC_KIND, "Type", PROBLEM, "Key")
node(PROBLEM_TEXT, "Text", "Source problem")
val(PROBLEM_TEXT, "Tone", "warning")
link(PROBLEM, "Output", PROBLEM_TEXT, "Content")

# 2. The JSON field template
node(TPL, "UITemplate", "JSON field")
node(BODY, "UISurfaceNode", "JSON field body")
node(HEAD, "Text", "Group heading")
node(TEXT, "WidgetTextField", "Text value")
node(NUM, "WidgetNumberField", "Number value")
val(NUM, "Digit Grouping", False)
node(FLAG, "WidgetSwitch", "On/off value")
val(FLAG, "Control", "Checkbox")
for w in (TEXT, NUM, FLAG):
    val(w, "Label position", "Left")
node(EMPTY, "Text", "Empty value")
node(KIND, "TypeOf", "What kind of value",
     "One node answers every question the field needs: which widget to show.")
node(PICK, "SelectByKey", "Pick the edited value",
     "Hands back the value of whichever widget is showing; a group or an empty "
     "value passes through as it came.")
op("set_surface_layout", node_id=BODY, layout={
    "direction": "column", "gap": 4, "padding": 0,
    "children": [{"widget": w} for w in (HEAD, TEXT, NUM, FLAG, EMPTY)],
})
link(BODY, "ReactUI", TPL, "UI")

# Parameter 1: the value
for target, sock in ((TEXT, "Initial Value"), (NUM, "Initial Value"),
                     (FLAG, "Initial Value"), (KIND, "Value"), (PICK, "Default")):
    link(TPL, "Parameter 1", target, sock)
# Parameter 2: the key, as every widget's label
for target in (TEXT, NUM, FLAG):
    link(TPL, "Parameter 2", target, "Label")
link(TPL, "Parameter 2", HEAD, "Content")
val(HEAD, "Variant", "h3")
val(HEAD, "Tone", "primary")
# not {{key}}: an input called key is taken as React's key and breaks the text
val(EMPTY, "Content", "{{name}}: *no value*")
val(EMPTY, "Tone", "muted")
link(TPL, "Parameter 2", EMPTY, "name")
# Parameter 3: whether the row is a nested group, which shows the heading
link(TPL, "Parameter 3", BODY, "Dynamic text visible")
# one Type of shows the widget that suits the value
link(KIND, "Is String", BODY, "Text Field visible")
link(KIND, "Is Number", BODY, "Number Field visible")
link(KIND, "Is Boolean", BODY, "Switch visible")
link(KIND, "Is empty", BODY, "Dynamic text 2 visible")
# which widget wins
link(KIND, "Type", PICK, "Key")
link(TEXT, "Out", PICK, "String")
link(NUM, "Out", PICK, "Number")
link(FLAG, "Out", PICK, "Boolean")
link(PICK, "Output", TPL, "Output 1")

# 3. The form: the template once per value, at every depth
node(FORM, "RepeatTemplate", "JSON form",
     "Expand nested walks the JSON: a heading row per group, a field row per "
     "value, indented by depth. Output is the JSON with every edit in place.")
val(FORM, "Template", "JSON field")
val(FORM, "Parameter 2 from", "key")
val(FORM, "Parameter 3 from", "group")
val(FORM, "Expand nested", True)
val(FORM, "Indent", 20)
val(FORM, "Gap", 8)
val(FORM, "Max items", 200)
val(FORM, "Empty text", "Drop or paste a JSON object above to get its form.")
link(ONLY_JSON, "Output", FORM, "Items")
node(RESET, "WidgetButton", "Undo all edits")
val(RESET, "Label", "Undo all edits")
link(RESET, "Out", FORM, "Clear edits")

# 4. The edited JSON, shown and downloaded
node(FORMAT, "CustomFunction", "Format the edited JSON")
val(FORMAT, "Code",
    "(settings) => {\n"
    "  // a code block keeps the indentation and reads as data, not as Markdown\n"
    "  return '```json\\n' + JSON.stringify(settings, null, 2) + '\\n```';\n"
    "}")
link(FORM, "Output", FORMAT, "settings")
node(RESULT, "Text", "Edited JSON")
link(FORMAT, "OutData", RESULT, "Content")

node(FILE_NAME, "CustomFunction", "Name the download",
     "Keeps the dropped file's name, so the download can replace it.")
val(FILE_NAME, "Code",
    "(info) => {\n"
    "  const last = info && info.length ? info[info.length - 1] : null;\n"
    "  return last && last.name ? last.name : 'settings.json';\n"
    "}")
link(DROP, "FileInfo", FILE_NAME, "info")
node(SAVE, "SaveFile", "Save the JSON file",
     "Runs only on a press of Download JSON; it writes objects as indented JSON.")
op("add_trigger_input", node_id=SAVE)
link(FORM, "Output", SAVE, "Data")
link(FILE_NAME, "OutData", SAVE, "File Name")
node(DOWNLOAD, "WidgetButton", "Download JSON")
val(DOWNLOAD, "Label", "Download JSON")
link(DOWNLOAD, "Out", SAVE, "Trigger 1")

if len(sys.argv) > 1 and sys.argv[1] == "inspect":
    op("inspect_nodes", node_ids=[DROP, SAVE, SOURCE, FORM])

# The page
TRANSPARENT = {"r": 0, "g": 0, "b": 0, "a": 0}
node(PAGE, "UISurfaceNode", "JSON form page")
op("set_surface_layout", node_id=PAGE, layout={
    "direction": "column", "gap": 16, "padding": 24,
    "props": {"maxWidth": "lg"},
    "children": [
        {"text": "# JSON form", "variant": "h1"},
        {"text": "Drop or paste any JSON. Every value gets the field that "
                 "suits it: text, a number or a checkbox, and nested groups "
                 "become headings. Edit the form, then download the JSON.",
         "tone": "muted"},
        {"direction": "column", "gap": 12, "padding": 16,
         "emphasis": "subtle", "tone": "neutral",
         "children": [
             {"text": "Your JSON", "variant": "h2"},
             {"text": "Drop a file, or paste JSON into the box. Lines "
                      "starting with // are skipped.", "tone": "muted"},
             {"direction": "row", "gap": 12, "children": [
                 {"widget": DROP, "width": "100%"},
                 {"widget": SOURCE, "width": "100%"},
             ]},
             {"widget": PROBLEM_TEXT, "props": {"minHeight": "24px"}},
         ]},
        {"direction": "row", "gap": 16, "children": [
            {"direction": "column", "gap": 12, "padding": 16,
             "emphasis": "strong", "tone": "neutral", "width": "100%",
             "labelWidth": 140,
             "children": [
                 {"text": "Form", "variant": "h2"},
                 {"widget": FORM, "props": {"background": TRANSPARENT}},
                 {"widget": RESET},
             ]},
            {"direction": "column", "gap": 12, "padding": 16,
             "emphasis": "subtle", "tone": "neutral", "width": "100%",
             "props": {"customStyles": {"flexShrink": 2}},
             "children": [
                 {"text": "Edited JSON", "variant": "h2"},
                 {"widget": DOWNLOAD},
                 {"widget": RESULT, "props": {"minHeight": "24px"}},
             ]},
        ]},
    ],
})
op("set_default_surface", node_id=PAGE)
op("inspect_warnings_and_errors")
json.dump(ops, sys.stdout, indent=1, ensure_ascii=False)
