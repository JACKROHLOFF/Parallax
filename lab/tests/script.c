// script: JavaScriptCore runs a script on several threads. Its allocator reads the thread register itself, which only macOS fills
// in; dyld has to rewrite those reads in every library it loads (Apple Silicon).
#include <pthread.h>
#include <stddef.h>
#include <stdio.h>
// From JavaScriptCore's public headers, which Darling's source doesn't have in its SDK.
typedef const struct OpaqueJSContext *JSContextRef;
typedef struct OpaqueJSContext *JSGlobalContextRef;
typedef struct OpaqueJSString *JSStringRef;
typedef const struct OpaqueJSValue *JSValueRef;
JSGlobalContextRef JSGlobalContextCreate(void *globalObjectClass);
void JSGlobalContextRelease(JSGlobalContextRef);
JSStringRef JSStringCreateWithUTF8CString(const char *);
void JSStringRelease(JSStringRef);
JSValueRef JSEvaluateScript(JSContextRef, JSStringRef script, void *thisObject, JSStringRef sourceURL, int line, JSValueRef *exception);
double JSValueToNumber(JSContextRef, JSValueRef, JSValueRef *exception);
static void *work(void *number)
{
	JSGlobalContextRef context = JSGlobalContextCreate(NULL);
	JSStringRef text = JSStringCreateWithUTF8CString(
		"var kept = []; for (var i = 0; i < 20000; i++) kept.push({ n: i, s: 'x' + i }); kept.reduce(function (a, b) { return a + b.n; }, 0)");
	JSValueRef failed = NULL, value = JSEvaluateScript(context, text, NULL, NULL, 1, &failed);
	double got = value ? JSValueToNumber(context, value, NULL) : -1;
	JSStringRelease(text);
	JSGlobalContextRelease(context);
	*(int *)number = got == 199990000.0;
	return NULL;
}

int main(void)
{
	int right[5] = { 0 }, total = 0;
	pthread_t threads[4];
	work(&right[4]);
	for (int i = 0; i < 4; i++) pthread_create(&threads[i], NULL, work, &right[i]);
	for (int i = 0; i < 4; i++) pthread_join(threads[i], NULL);
	for (int i = 0; i < 5; i++) total += right[i];
	printf("%d of 5 right\n", total);
	return total != 5;
}
