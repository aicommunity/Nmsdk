    Wizard& task(){ return wizard; }
    void pulse(){ SendMessageW(top,WM_TIMER,1,0); }
    void put(Field id,const std::string& text){
        if (!SetWindowTextW(lines_[id].box,wide(text).c_str())) throw std::runtime_error("field missing");
    }
    void choose(Field id,int i){
        if (SendMessageW(lines_[id].box,CB_SETCURSEL,i,0)==CB_ERR) throw std::runtime_error("selector missing");
        SendMessageW(content,WM_COMMAND,MAKEWPARAM(First+id,CBN_SELCHANGE),LPARAM(lines_[id].box));
        MSG m{};
        while (PeekMessageW(&m,top,WM_APP+1,WM_APP+1,PM_REMOVE)) DispatchMessageW(&m);
    }
    void go(){SendMessageW(next,BM_CLICK,0,0);}
    void previous(){SendMessageW(back,BM_CLICK,0,0);}
    void abort(){SendMessageW(close,BM_CLICK,0,0);}
    void approve(){SendMessageW(confirm,BM_CLICK,0,0);}
    void extension(){SendMessageW(addon,BM_CLICK,0,0);}
    void toggle(std::size_t i){ SendMessageW(choices.at(i),BM_CLICK,0,0); }
    selection::Choices checked() const {
        selection::Choices result;
        for (std::size_t i=0;i<choices.size();++i)
            result.set(i,choices[i] && chosen(choices[i]));
        return result;
    }
    bool enabled(){return IsWindowEnabled(next)!=FALSE;}
    std::string pageText(){return value(details);}
    void capture(const std::string& number){
        // Render just our client area, on an independent, non-interactive desktop.
        DWORD id=0;
        if (!IsWindowVisible(top) || GetWindowThreadProcessId(top,&id)!=GetCurrentThreadId() ||
            id!=GetCurrentProcessId()) throw std::runtime_error("private test window required");
        RECT area{};
        GetClientRect(top,&area);
        if (area.right<=0 || area.bottom<=0) throw std::runtime_error("empty native frame");
        std::cout<<"Win32 "<<number<<" "<<area.right<<"x"<<area.bottom<<" DPI "<<dpi<<" body "<<full<<'\n';
        for (auto h:{next,back,close,confirm}) {
            if (!h || !(GetWindowLongPtrW(h,GWL_STYLE)&WS_VISIBLE)) continue;
            RECT r{};GetClientRect(h,&r);
            auto dc=GetDC(h);
            auto old=SelectObject(dc,font);
            SIZE size{};auto s=wide(value(h));
            GetTextExtentPoint32W(dc,s.data(),int(s.size()),&size);
            SelectObject(dc,old);ReleaseDC(h,dc);
            if (r.right<size.cx+px(h==confirm?24:10) || r.bottom<size.cy) throw std::runtime_error("button clipped");
        }
        HDC display=GetDC(top), dc=CreateCompatibleDC(display);
        BITMAPINFO info{};
        auto& b=info.bmiHeader;
        b.biSize=sizeof(BITMAPINFOHEADER);b.biWidth=area.right;b.biHeight=area.bottom;
        b.biPlanes=1;b.biBitCount=32;b.biCompression=BI_RGB;
        b.biSizeImage=DWORD(area.right*area.bottom*4);
        void* bits=nullptr;
        auto bitmap=CreateDIBSection(display,&info,DIB_RGB_COLORS,&bits,nullptr,0);
        if (!bitmap || !bits) throw std::runtime_error("test image");
        auto previous=SelectObject(dc,bitmap);
        const auto painted=PrintWindow(top,dc,PW_CLIENTONLY);
        GdiFlush();
        BITMAPFILEHEADER hdr{};
        hdr.bfType=0x4d42;
        hdr.bfOffBits=sizeof(hdr)+sizeof(b);
        hdr.bfSize=hdr.bfOffBits+b.biSizeImage;
        std::ofstream out("gui"+number+".bmp",std::ios::binary);
        out.write(reinterpret_cast<const char*>(&hdr),sizeof(hdr));
        out.write(reinterpret_cast<const char*>(&b),sizeof(b));
        out.write(static_cast<const char*>(bits),b.biSizeImage);
        SelectObject(dc,previous);
        DeleteObject(bitmap);
        DeleteDC(dc);
        ReleaseDC(top,display);
        if (!out || !painted) throw std::runtime_error("test image");
    }
