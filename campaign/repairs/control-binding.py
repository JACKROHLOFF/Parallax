import re
A='src/external/cocotron/AppKit/'
p=A+'NSControl.m'; s=open(p).read()
names=['setObjectValue: (id<NSCopying>) object','setStringValue: (NSString *) value','setIntValue: (int) value','setFloatValue: (float) value','setDoubleValue: (double) value','setIntegerValue: (NSInteger) value','setAttributedStringValue: (NSAttributedString *) value']
first=s.index('- (void) '+names[0]+' {')
for n in names:
    i=s.index('- (void) '+n+' {'); j=s.index('\n}\n',i); b=s[i:j]
    m=re.search(r'\n    (\[(?:\(NSCell \*\) )?\[self selectedCell\] set\w+: \w+\];)',b); assert m,n
    b=b[:m.start()]+'\n    _NSControlProgramValue setting;\n    _NSControlBeginProgramValue(&setting, self);\n    @try {\n        '+m[1]+'\n    } @finally {\n        _NSControlEndProgramValue(&setting);\n    }'+b[m.end():]
    s=s[:i]+b+s[j:]
k=s.index('@implementation NSControl\n')
s=s[:k]+'''// A binding writes to the model what a person enters, which goes through the cell. What the program itself sets with the
// control's setters only changes the display: the model may not even have a setter for it. The controls that are being
// set, innermost first.
static __thread _NSControlProgramValue *programValues;

void _NSControlBeginProgramValue(_NSControlProgramValue *setting, NSControl *control) {
    setting->control = control;
    setting->outer = programValues;
    programValues = setting;
}

void _NSControlEndProgramValue(_NSControlProgramValue *setting) {
    programValues = setting->outer;
}

BOOL _NSControlHasProgramValue(id source) {
    for (_NSControlProgramValue *setting = programValues; setting != NULL; setting = setting->outer)
        if (source == setting->control || source == [setting->control selectedCell])
            return YES;
    return NO;
}

'''+s[k:]
last=[m.end() for m in re.finditer(r'^#\s*(?:import|include) .*$',s[:k],flags=re.M)][-1]
s=s[:last]+'\n#import "NSKeyValueBinding/NSControlProgramValue.h"'+s[last:]; open(p,'w').write(s)
open(A+'NSKeyValueBinding/NSControlProgramValue.h','w').write('''// Tells bindings that the program, not a person, is setting the value of a control (NSControl.m).
#import <AppKit/NSControl.h>

typedef struct _NSControlProgramValue {
    NSControl *control;
    struct _NSControlProgramValue *outer;
} _NSControlProgramValue;

void _NSControlBeginProgramValue(_NSControlProgramValue *setting, NSControl *control);
void _NSControlEndProgramValue(_NSControlProgramValue *setting);
BOOL _NSControlHasProgramValue(id source);
''')
p=A+'NSTextField.m'; s=open(p).read()
a="    @try {\n        store([self selectedCell], value);\n"; assert s.count(a)==1
s=s.replace(a,"    _NSControlProgramValue setting;\n    _NSControlBeginProgramValue(&setting, self);\n"+a)
b="    } @finally {\n        NS_EXTRA(NSTextField, self)->_suppressesEditorFlush = wasSuppressing;\n"; i=s.index(a); j=s.index(b,i)
s=s[:j]+"    } @finally {\n        _NSControlEndProgramValue(&setting);\n        NS_EXTRA(NSTextField, self)->_suppressesEditorFlush = wasSuppressing;\n"+s[j+len(b):]
last=[m.end() for m in re.finditer(r'^#\s*(?:import|include) .*$',s[:s.index('@implementation')],flags=re.M)][-1]
s=s[:last]+'\n#import "NSKeyValueBinding/NSControlProgramValue.h"'+s[last:]; open(p,'w').write(s)
p=A+'NSKeyValueBinding/NSBinder.m'; s=open(p).read()
a="        if (context == &NSBinderChangeContext) {\n            [self stopObservingChanges];\n"; assert s.count(a)==1
s=s.replace(a,"        if (context == &NSBinderChangeContext) {\n            if (_NSControlHasProgramValue(_source))\n                return;\n            [self stopObservingChanges];\n")
s=s.replace('#import "NSObject+BindingSupport.h"\n','#import "NSControlProgramValue.h"\n#import "NSObject+BindingSupport.h"\n',1); open(p,'w').write(s)
