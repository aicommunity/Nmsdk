#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0A00
#endif
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <commctrl.h>
#include <shobjidl.h>
#include <shellapi.h>
#include "Wizard.h"
#include <algorithm>
#include <array>
#ifdef NM_WIZARD_TEST
#include "CheckUI.h"
#endif

namespace nm::setup::wizard {
namespace {
constexpr int Third=20, Change=21, Exit=22, Confirm=23, Addon=24, First=40, Pick=60, Body=80, Details=81;
constexpr int Option=90;
std::wstring wide(const std::string& value) { return fs::u8path(value).native(); }
std::string value(HWND control) {
    std::wstring s(static_cast<size_t>(GetWindowTextLengthW(control))+1,L'\0');
    s.resize(GetWindowTextW(control,s.data(),int(s.size())));
    return fs::path(s).u8string();
}
std::string lines(const std::string& s) {
    std::string text;
    for (char c : s) {
        if (c=='\n') text+='\r';
        text+=c;
    }
    return text;
}
bool chosen(HWND h) { return SendMessageW(h,BM_GETCHECK,0,0)==BST_CHECKED; }
class Window {
    Wizard wizard;
    HWND top=nullptr, content=nullptr, headline=nullptr, note=nullptr;
    HWND next=nullptr, back=nullptr, close=nullptr, confirm=nullptr, addon=nullptr;
    HWND status=nullptr, bar=nullptr, details=nullptr;
    HFONT font=nullptr, heading=nullptr;
    HBRUSH banner=CreateSolidBrush(RGB(26,54,76)), paper=CreateSolidBrush(RGB(255,255,255));
    int dpi=96, full=0, offset=0;
    struct Line { HWND label=nullptr, box=nullptr, pick=nullptr; };
    std::array<Line,Count> lines_{};
    std::array<HWND,componentLabels.size()> choices{};
    std::vector<HWND> generated;
    Page page;
    int px(int n) const { return MulDiv(n,dpi,96); }
    HWND create(HWND parent, const wchar_t* kind, const std::string& text, DWORD flags, int id=0, bool inset=false) {
        auto ctl=CreateWindowExW(inset?WS_EX_CLIENTEDGE:0,kind,wide(text).c_str(),
             WS_VISIBLE|WS_CHILD|flags,0,0,1,1,parent,reinterpret_cast<HMENU>(INT_PTR(id)),GetModuleHandleW(nullptr),nullptr);
        if (!ctl) throw Error(Code::io,"control creation");
        SendMessageW(ctl,WM_SETFONT,WPARAM(font),FALSE);
        if (parent==content) generated.push_back(ctl);
        return ctl;
    }
    void fonts() {
        auto make=[&](int size,int weight){
            return CreateFontW(-px(size),0,0,0,weight,FALSE,FALSE,FALSE,DEFAULT_CHARSET,OUT_DEFAULT_PRECIS,
                               CLIP_DEFAULT_PRECIS,CLEARTYPE_QUALITY,DEFAULT_PITCH,L"Segoe UI");
        };
        auto old=font,oldHeading=heading;
        font=make(15,FW_NORMAL);
        heading=make(22,FW_SEMIBOLD);
        if (headline) {
            SendMessageW(headline,WM_SETFONT,WPARAM(heading),TRUE);
            for (auto ctl : {note,next,back,close}) SendMessageW(ctl,WM_SETFONT,WPARAM(font),TRUE);
            for (auto ctl : generated) SendMessageW(ctl,WM_SETFONT,WPARAM(font),TRUE);
        }
        if (old) DeleteObject(old);
        if (oldHeading) DeleteObject(oldHeading);
    }
    void init() {
        dpi=int(GetDpiForWindow(top));
        fonts();
        headline=create(top,L"STATIC","",SS_LEFT|SS_NOPREFIX);
        SendMessageW(headline,WM_SETFONT,WPARAM(heading),FALSE);
        note=create(top,L"STATIC","",SS_LEFT|SS_NOPREFIX);
        content=CreateWindowExW(WS_EX_CONTROLPARENT,L"NMSetupBody",L"",WS_VISIBLE|WS_CHILD|WS_VSCROLL|WS_CLIPCHILDREN,
                     0,0,1,1,top,reinterpret_cast<HMENU>(INT_PTR(Body)),GetModuleHandleW(nullptr),this);
        if (!content) throw Error(Code::io,"content creation");
        back=create(top,L"BUTTON","",WS_TABSTOP|BS_PUSHBUTTON,Change);
        next=create(top,L"BUTTON","",WS_TABSTOP|BS_DEFPUSHBUTTON,Third);
        close=create(top,L"BUTTON","Отмена",WS_TABSTOP|BS_PUSHBUTTON,Exit);
        rebuild();
        SetTimer(top,1,70,nullptr);
    }
    void read() {
        auto& f=wizard.form;
        for (const auto& row:page.fields) {
            auto h=lines_[row.id].box;
            if (row.options.empty()) f.text[row.id]=value(h);
            else {
                int index=int(SendMessageW(h,CB_GETCURSEL,0,0));
                if (index<0 || size_t(index)>=row.options.size()) continue;
                if (row.id==ActionId) f.action=index;
                if (row.id==Platform) f.platform=index;
                if (row.id==Format) f.format=index;
                if (row.id==StartMode) f.mode=index;
            }
        }
        if (addon) f.addon=chosen(addon);
    }
    void updateChoices() {
        page=wizard.page();
        for (std::size_t i=0;i<choices.size();++i)
            SendMessageW(choices[i],BM_SETCHECK,wizard.form.requested.test(i)?BST_CHECKED:BST_UNCHECKED,0);
        SendMessageW(lines_[PresetId].box,CB_SETCURSEL,wizard.form.preset,0);
        SetWindowTextW(details,wide(lines(page.details)).c_str());
        EnableWindow(next,page.canAdvance);
    }
    void pick(Field field) {
        IFileOpenDialog* dialog=nullptr;
        if (FAILED(CoCreateInstance(CLSID_FileOpenDialog,nullptr,CLSCTX_INPROC_SERVER,IID_PPV_ARGS(&dialog)))) return;
        FILEOPENDIALOGOPTIONS flags{};
        dialog->GetOptions(&flags);
        dialog->SetOptions(flags|FOS_PICKFOLDERS|FOS_FORCEFILESYSTEM|FOS_DONTADDTORECENT|FOS_PATHMUSTEXIST);
        dialog->SetTitle(field==Destination && wizard.form.action==0 ? L"Родительская папка" : L"Выберите папку");
        IShellItem* item=nullptr;
        if (SUCCEEDED(dialog->Show(top)) && SUCCEEDED(dialog->GetResult(&item))) {
            PWSTR dir=nullptr;
            if (SUCCEEDED(item->GetDisplayName(SIGDN_FILESYSPATH,&dir))) {
                auto selected=selectedFolder(dir,wizard.form.action,field);
                SetWindowTextW(lines_[field].box,selected.c_str());
                CoTaskMemFree(dir);
            }
            item->Release();
        }
        dialog->Release();
    }
    void rebuild(int focus=0) {
        for (auto h:generated) DestroyWindow(h);
        generated.clear();
        lines_={};
        choices={};
        details=confirm=addon=status=bar=nullptr;
        offset=0;
        page=wizard.page();
        SetWindowTextW(headline,wide(page.header).c_str());
        SetWindowTextW(note,wide(page.note).c_str());
        SetWindowTextW(next,wide(page.next).c_str());
        SetWindowTextW(back,wide(page.back).c_str());
        ShowWindow(next,page.next.empty()?SW_HIDE:SW_SHOW);
        ShowWindow(back,page.back.empty()?SW_HIDE:SW_SHOW);
        ShowWindow(close,wizard.stage()==Stage::done || wizard.stage()==Stage::live?SW_HIDE:SW_SHOW);
        SetWindowTextW(close,wizard.busy()?L"Прервать":L"Отмена");
        EnableWindow(close,TRUE);
        EnableWindow(next,!page.ask && page.canAdvance);
        const auto& f=wizard.form;
        for (const auto& row:page.fields) {
            const auto id=row.id;
            auto& line=lines_[id];
            line.label=create(content,L"STATIC",row.label,SS_NOPREFIX|SS_LEFT);
            if (!row.options.empty()) {
                line.box=create(content,L"COMBOBOX","",CBS_DROPDOWNLIST|WS_TABSTOP|WS_VSCROLL,First+id);
                for (auto& s : row.options) SendMessageW(line.box,CB_ADDSTRING,0,LPARAM(wide(s).c_str()));
                int index=id==ActionId?f.action:id==Format?f.format:id==StartMode?f.mode:id==PresetId?f.preset:f.platform;
                SendMessageW(line.box,CB_SETCURSEL,index,0);
            } else {
                DWORD style=id==Pins ? ES_MULTILINE|ES_WANTRETURN|ES_AUTOVSCROLL|WS_VSCROLL : ES_AUTOHSCROLL;
                line.box=create(content,L"EDIT",f.text[id],WS_TABSTOP|style,First+id,true);
                SendMessageW(line.box,EM_SETLIMITTEXT,32767,0);
            }
            if (row.directory) line.pick=create(content,L"BUTTON","Обзор…",WS_TABSTOP|BS_PUSHBUTTON,Pick+id);
        }
        if (page.showAddon) {
            addon=create(content,L"BUTTON","Проверить также дополнение Developer",WS_TABSTOP|BS_AUTOCHECKBOX,Addon);
            SendMessageW(addon,BM_SETCHECK,f.addon?BST_CHECKED:BST_UNCHECKED,0);
        }
        if (lines_[PresetId].box) {
            for (std::size_t i=0;i<choices.size();++i) {
                choices[i]=create(content,L"BUTTON",componentLabels[i],WS_TABSTOP|BS_AUTOCHECKBOX,Option+int(i));
                SendMessageW(choices[i],BM_SETCHECK,f.requested.test(i)?BST_CHECKED:BST_UNCHECKED,0);
            }
        }
        if (!page.details.empty()) details=create(content,L"EDIT",lines(page.details),
              WS_TABSTOP|ES_MULTILINE|ES_READONLY|WS_VSCROLL|ES_AUTOVSCROLL,Details,true);
        if (page.ask) confirm=create(content,L"BUTTON",confirmation(),WS_TABSTOP|BS_AUTOCHECKBOX,Confirm);
        if (wizard.busy()) {
            status=create(content,L"STATIC",wizard.progress().status,SS_LEFT|SS_NOPREFIX);
            bar=create(content,PROGRESS_CLASSW,"",PBS_MARQUEE);
            SendMessageW(bar,PBM_SETMARQUEE,TRUE,40);
        }
        layout();
        auto target=focus?GetDlgItem(content,focus):nullptr;
        if (!target) target=lines_[PresetId].box;
        if (!target) target=lines_[StartMode].box;
        if (!target && wizard.stage()==Stage::live) target=page.next.empty()?details:next;
        if (!target) target=lines_[ActionId].box ? lines_[ActionId].box : wizard.busy()?close : confirm?confirm:next;
        SetFocus(target);
    }
    void layout() {
        if (!content || !close) return;
        RECT r{};
        GetClientRect(top,&r);
        int width=r.right,height=r.bottom,margin=px(26);
        MoveWindow(headline,margin,px(14),width-2*margin,px(36),TRUE);
        MoveWindow(note,margin,px(54),width-2*margin,px(54),TRUE);
        const int area=std::max(px(40),height-px(183));
        MoveWindow(content,0,px(110),width,area,TRUE);
        const int inner=width-2*margin-GetSystemMetricsForDpi(SM_CXVSCROLL,dpi);
        auto rows=[&](bool draw) {
            int y=px(13);
            auto place=[&](HWND h,int x,int w,int size){ if (draw && h) MoveWindow(h,margin+x,y-offset,w,size,TRUE); };
            for (const auto& row:page.fields) {
                auto& line=lines_[row.id];
                RECT box{0,0,inner,0};
                HDC dc=GetDC(content);
                auto old=SelectObject(dc,font);
                auto text=wide(row.label);
                DrawTextW(dc,text.c_str(),-1,&box,DT_CALCRECT|DT_WORDBREAK|DT_NOPREFIX);
                SelectObject(dc,old);
                ReleaseDC(content,dc);
                int labelH=std::max(px(20),int(box.bottom))+px(2);
                place(line.label,0,inner,labelH);
                y+=labelH;
                int h=px(row.id==Pins?54:29);
                place(line.box,0,inner-(row.directory?px(104):0),row.options.empty()?h:px(260));
                place(line.pick,inner-px(96),px(96),h);
                y+=h+px(11);
            }
            if (addon) { place(addon,0,inner,px(28)); y+=px(38); }
            if (lines_[PresetId].box) {
                const int width=inner/2;
                for (std::size_t i=0;i<choices.size();i+=2) {
                    place(choices[i],0,width,px(28));
                    place(choices[i+1],width,inner-width,px(28));
                    y+=px(33);
                }
                y+=px(6);
            }
            if (details) {
                const auto dh=std::max(px(140),area-y-px(confirm?60:17));
                place(details,0,inner,dh); y+=dh+px(10);
            }
            if (confirm) { place(confirm,0,inner,px(30)); y+=px(40); }
            if (bar) { place(status,0,inner,px(56)); y+=px(60); place(bar,0,inner,px(16));y+=px(25); }
            return y;
        };
        full=rows(false);
        offset=std::clamp(offset,0,std::max(0,full-area));
        SCROLLINFO si{sizeof(si),SIF_RANGE|SIF_PAGE|SIF_POS,0,full-1,UINT(area),offset,0};
        SetScrollInfo(content,SB_VERT,&si,TRUE);
        rows(true);
        const auto y=height-px(54);
        const auto x=width-margin;
        MoveWindow(back,margin,y,px(174),px(36),TRUE);
        MoveWindow(next,x-px(wizard.stage()==Stage::done || wizard.stage()==Stage::live?188:329),y,px(188),px(36),TRUE);
        MoveWindow(close,x-px(130),y,px(130),px(36),TRUE);
        InvalidateRect(top,nullptr,TRUE);
    }
    void scrollTo(HWND h) {
        if (!h || GetParent(h)!=content) return;
        RECT a{},b{};
        GetWindowRect(content,&a);GetWindowRect(h,&b);
        int change=b.bottom>a.bottom?b.bottom-a.bottom+px(6):b.top<a.top?b.top-a.top-px(25):0;
        if (change) {offset+=change; layout();}
    }
    void handle(int id,int event) {
        if (id==Exit) {
            if (wizard.busy()) { wizard.cancel();EnableWindow(close,FALSE); }
            else if (wizard.closeRequested()) DestroyWindow(top);
            else rebuild();
        } else if (id==Third && IsWindowEnabled(next) && !wizard.busy()) {
            if (wizard.stage()==Stage::edit || wizard.stage()==Stage::done) read();
#ifdef NMSDK_SETUP_LAUNCH
            if (wizard.stage()==Stage::live) {
                if (wizard.browse()) {
#ifdef NM_START_TEST
                    ++browserRequests;
#else
                    if (INT_PTR(ShellExecuteW(top,L"open",wide(localUrl).c_str(),nullptr,nullptr,SW_SHOW))<=32)
                        wizard.browseFailed();
#endif
                }
                rebuild();
                return;
            }
#endif
            if (wizard.advance(confirm && chosen(confirm))) DestroyWindow(top);
            else rebuild();
        } else if (id==Change) {
            wizard.back(); rebuild();
        } else if (id==Confirm && event==BN_CLICKED) EnableWindow(next,chosen(confirm));
        else if (id>=Option && id<Option+int(choices.size()) && event==BN_CLICKED) {
            const auto i=std::size_t(id-Option);
            wizard.form.chooseComponent(i,chosen(choices[i]));
            updateChoices();
        } else if (id>=First && id<=First+PresetId &&
                 (event==CBN_SELENDOK || (event==CBN_SELCHANGE &&
                    !SendMessageW(lines_[id-First].box,CB_GETDROPPEDSTATE,0,0)))) {
            if (id==First+PresetId) {
                wizard.form.choosePreset(int(SendMessageW(lines_[PresetId].box,CB_GETCURSEL,0,0)));
                updateChoices();
                return;
            }
            read();
            if (id!=First+Platform) PostMessageW(top,WM_APP+1,id,0);
        } else if (id>=Pick && id<Pick+Count && event==BN_CLICKED) pick(Field(id-Pick));
    }
    static LRESULT CALLBACK proc(HWND h,UINT msg,WPARAM w,LPARAM l) {
        auto self=reinterpret_cast<Window*>(GetWindowLongPtrW(h,GWLP_USERDATA));
        if (msg==WM_NCCREATE) {
            self=static_cast<Window*>(reinterpret_cast<CREATESTRUCTW*>(l)->lpCreateParams);
            SetWindowLongPtrW(h,GWLP_USERDATA,LONG_PTR(self));
            if (!self->top) self->top=h;
        }
        if (!self) return DefWindowProcW(h,msg,w,l);
        try { return self->message(h,msg,w,l); }
        catch (...) { PostQuitMessage(74);return 0; }
    }
    LRESULT message(HWND h,UINT msg,WPARAM w,LPARAM l) {
        switch (msg) {
        case WM_CREATE: if (h==top) init(); return 0;
        case WM_APP+1: if (wizard.stage()==Stage::edit || wizard.stage()==Stage::done) { read(); rebuild(int(w)); } return 0;
        case WM_COMMAND: handle(LOWORD(w),HIWORD(w)); return 0;
        case WM_CLOSE: handle(Exit,0); return 0;
        case WM_DESTROY: if (h==top) PostQuitMessage(0); return 0;
        case WM_SIZE: if (h==top) layout(); return 0;
        case WM_GETMINMAXINFO:
            if (h==top) reinterpret_cast<MINMAXINFO*>(l)->ptMinTrackSize={px(580),px(410)};
            return 0;
        case WM_DPICHANGED:
            if (h==top) {
                dpi=HIWORD(w);
                const auto box=reinterpret_cast<RECT*>(l);
                fonts();
                SetWindowPos(h,nullptr,box->left,box->top,box->right-box->left,box->bottom-box->top,SWP_NOZORDER);
                layout();
            }
            return 0;
        case WM_CTLCOLORSTATIC:
            if (HWND(l)==headline || HWND(l)==note) {
                SetTextColor(HDC(w),RGB(255,255,255));SetBkColor(HDC(w),RGB(26,54,76));return LRESULT(banner);
            }
            if (HWND(l)==details) {SetBkColor(HDC(w),RGB(255,255,255)); return LRESULT(paper);}
            SetBkMode(HDC(w),TRANSPARENT);
            return LRESULT(paper);
        case WM_ERASEBKGND: {
            RECT r{};GetClientRect(h,&r);
            FillRect(HDC(w),&r,paper);
            if (h==top) {r.bottom=px(110);FillRect(HDC(w),&r,banner);}
            return 1;
        }
        case WM_VSCROLL:
            switch (LOWORD(w)) {
            case SB_LINEDOWN: offset+=px(28);break;
            case SB_LINEUP:offset-=px(28);break;
            case SB_PAGEUP: offset-=px(150);break;
            case SB_PAGEDOWN:offset+=px(150);break;
            case SB_THUMBTRACK: offset=HIWORD(w);break;
            default:return 0;
            }
            layout();return 0;
        case WM_MOUSEWHEEL: offset-=GET_WHEEL_DELTA_WPARAM(w)*px(56)/WHEEL_DELTA;layout();return 0;
        case WM_TIMER:
            if (wizard.poll()) rebuild();
            else if (wizard.busy()) {
                auto p=wizard.progress();
                SetWindowTextW(status,wide(p.status).c_str());
                auto style=GetWindowLongPtrW(bar,GWL_STYLE);
                if (((style&PBS_MARQUEE)!=0)!=(p.percent<0)) {
                    SetWindowLongPtrW(bar,GWL_STYLE,style^PBS_MARQUEE);
                    SendMessageW(bar,PBM_SETMARQUEE,p.percent<0,40);
                }
                if (p.percent>=0) SendMessageW(bar,PBM_SETPOS,p.percent,0);
            }
            return 0;
        }
        return DefWindowProcW(h,msg,w,l);
    }
public:
    explicit Window(const fs::path& medium):wizard(medium) {}
    ~Window() {
        if (IsWindow(top)) DestroyWindow(top);
        if (font) DeleteObject(font);
        if (heading) DeleteObject(heading);
        DeleteObject(banner);
        DeleteObject(paper);
    }
    int exec() {
        INITCOMMONCONTROLSEX initControls{sizeof(initControls),ICC_PROGRESS_CLASS|ICC_STANDARD_CLASSES};
        InitCommonControlsEx(&initControls);
        WNDCLASSW c{}; c.lpfnWndProc=proc; c.hInstance=GetModuleHandleW(nullptr);
        c.hCursor=LoadCursorW(nullptr,MAKEINTRESOURCEW(32512)); c.lpszClassName=L"NMSetupBody";
        if (!RegisterClassW(&c)) return 74;
        c.lpszClassName=L"NMSetupWindow";
        if (!RegisterClassW(&c)) return 74;
        RECT work{};
        SystemParametersInfoW(SPI_GETWORKAREA,0,&work,0);
        int w=std::min(int(work.right-work.left),MulDiv(790,GetDpiForSystem(),96));
        int h=std::min(int(work.bottom-work.top),MulDiv(770,GetDpiForSystem(),96));
        if (!CreateWindowExW(WS_EX_CONTROLPARENT,c.lpszClassName,L"NeuroModeler  ·  Установка",
                WS_OVERLAPPEDWINDOW|WS_CLIPCHILDREN,CW_USEDEFAULT,CW_USEDEFAULT,w,h,nullptr,nullptr,c.hInstance,this)) return 74;
#ifdef NM_WIZARD_TEST
        ShowWindow(top,SW_SHOWNOACTIVATE);
        UpdateWindow(top);
#ifdef NM_START_TEST
        return checkStart(*this);
#else
        return check(*this);
#endif
#else
        ShowWindow(top,SW_SHOW);
        UpdateWindow(top);
        MSG msg{};
        while (GetMessageW(&msg,nullptr,0,0)>0) {
            const auto focused=GetFocus();
            const auto field=focused?GetDlgCtrlID(focused)-First:-1;
            if (msg.message==WM_KEYDOWN && (msg.wParam==VK_ESCAPE || msg.wParam==VK_RETURN) &&
                field>=0 && field<=PresetId && SendMessageW(focused,CB_GETDROPPEDSTATE,0,0)) {
                DispatchMessageW(&msg); // The combo accepts or restores its own selection.
                continue;
            }
            if (msg.message==WM_KEYDOWN && msg.wParam==VK_ESCAPE) { handle(Exit,0);continue; }
            if (msg.message==WM_KEYDOWN && msg.wParam==VK_RETURN && GetFocus()!=lines_[Pins].box) {
                if (focused==lines_[StartMode].box && focused) { SetFocus(next);continue; }
                auto focus=GetFocus();
                if (focus==back || focus==close || focus==confirm || focus==addon ||
                    (GetDlgCtrlID(focus)>=Option && GetDlgCtrlID(focus)<Option+int(choices.size())) ||
                    (GetDlgCtrlID(focus)>=Pick && GetDlgCtrlID(focus)<Pick+Count)) SendMessageW(focus,BM_CLICK,0,0);
                else handle(Third,0);
                continue;
            }
            if (IsDialogMessageW(top,&msg)) { if (msg.message==WM_KEYDOWN) scrollTo(GetFocus());continue; }
            TranslateMessage(&msg);DispatchMessageW(&msg);
        }
        return int(msg.wParam);
#endif
    }
#ifdef NM_WIZARD_TEST
#include "CheckWindows.inc"
#ifdef NM_START_TEST
    int browserRequests=0;
    void closeWhileBusy(){ SendMessageW(top,WM_CLOSE,0,0); }
#endif
#endif
};
} // namespace
int run(const fs::path& medium) {
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    const auto hr=CoInitializeEx(nullptr,COINIT_APARTMENTTHREADED|COINIT_DISABLE_OLE1DDE);
    if (FAILED(hr)) return 74;
    struct Guard { ~Guard(){ CoUninitialize(); } } release;
    return Window(medium).exec();
}
} // namespace nm::setup::wizard
