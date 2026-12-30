"""Operator-only private setup. No credentials are accepted through the app/browser."""
import json
from pathlib import Path
from queue import Queue, Empty
import threading
import tkinter as tk
from tkinter import ttk

from app.revit_cloud import RevitCloud, RevitCloudConfig
from app.settings import save_settings


def main():
    root=tk.Tk();root.title('BIM Insight - Kết nối Supabase');root.geometry('650x360');root.resizable(False,False)
    frame=ttk.Frame(root,padding=24);frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='Kết nối Revit 65 với Supabase',font=('Segoe UI',15,'bold')).pack(anchor='w',pady=(0,10))
    ttk.Label(frame,text='Nhập key trực tiếp tại đây. Key được mã hóa trên máy cho backend phát triển,\nkhông gửi vào chat, trình duyệt hoặc bộ cài.',wraplength=590).pack(anchor='w',pady=(0,16))
    ttk.Label(frame,text='Project URL').pack(anchor='w')
    endpoint=ttk.Entry(frame,width=80);endpoint.insert(0,'https://theyqrzfubixcclnxlpl.supabase.co');endpoint.pack(fill='x',pady=(3,12))
    ttk.Label(frame,text='Secret API key (sb_secret_... hoặc service_role legacy)').pack(anchor='w')
    key=ttk.Entry(frame,show='•',width=80);key.pack(fill='x',pady=(3,12));key.focus_set()
    message=tk.StringVar(value='Supabase → Project Settings → API Keys → Secret keys.')
    ttk.Label(frame,textvariable=message,wraplength=590).pack(anchor='w',pady=(3,12))
    queue=Queue();busy=False

    def poll():
        nonlocal busy
        try:result=queue.get_nowait()
        except Empty:root.after(200,poll);return
        busy=False;button.config(state='normal')
        if result:
            key.delete(0,'end');message.set('Đã kết nối và lưu cấu hình mã hóa. Có thể đóng cửa sổ này; khởi động lại app để nạp cấu hình.')
        else:message.set('Chưa kết nối được. Kiểm tra Project URL, Secret key, mạng và quyền project; key không được ghi vào log.')

    def save():
        nonlocal busy
        if busy:return
        busy=True;button.config(state='disabled');message.set('Đang kiểm tra kết nối và lưu cấu hình mã hóa…')
        url,value=endpoint.get().strip().rstrip('/'),key.get().strip()
        def work():
            try:
                config=RevitCloudConfig(url=url,secret_key=value)
                if RevitCloud(config).rpc('ping').get('ready') is not True:raise ValueError
                directory=Path(__file__).resolve().parents[2]/'data/inspections'
                save_settings(directory,'revit_cloud',config.private_values())
                result=Path(__file__).resolve().parents[2]/'.local/revit65-rollout-20261122/cloud-setup.json'
                result.parent.mkdir(parents=True,exist_ok=True)
                result.write_text(json.dumps({'configured':True,'url':url,'private_storage':'Windows DPAPI','secret_logged':False}),encoding='utf-8')
                queue.put(True)
            except Exception:queue.put(False)
        threading.Thread(target=work,daemon=True).start();root.after(200,poll)
    button=ttk.Button(frame,text='Kiểm tra và lưu kết nối',command=save);button.pack(anchor='e')
    root.bind('<Return>',lambda _:save());root.mainloop()


if __name__=='__main__':main()
