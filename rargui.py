#!/usr/bin/env python3
import configparser, os, shlex, shutil, sys, tempfile
from PyQt6.QtCore import QProcess, Qt, QTimer
from PyQt6.QtWidgets import *

STORE = "*.rar *.zip *.zipx *.cab *.7z *.ace *.arj *.bz2 *.gz *.lha *.lz *.lzh *.xz *.zst *.jpg *.mp3 *.mp4 *.mkv"

CFG = os.path.expanduser("~/.config/rargui")
PROFILES = os.path.join(CFG, "profiles.ini")
SAVED = ("rar method dic dicu vol volu update delete sfx solid rr test lock owner sym hard rrp rv pause after bg "
         "blake ident orig extra excl store paths separate double mail mailto shared gen mask ver "
         "tm tc ta high keepa when whenv atime").split()
TEXTS = {}

def load_language():
    try:
        with open(os.path.join(CFG, "language")) as f: lang = f.read().strip()
    except OSError: lang = "auto"
    if lang == "auto":
        lang = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG", "en")
    lang = lang[:2]
    for folder in (CFG, os.path.dirname(os.path.realpath(__file__))):
        path = os.path.join(folder, lang + ".txt")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                TEXTS.update(l.rstrip("\n").split("=", 1) for l in f if "=" in l)
            break

def T(t): return TEXTS.get(t, t)

def translate(root):
    for w in [root, *root.findChildren(QWidget)]:
        if w.isWindow(): w.setWindowTitle(T(w.windowTitle()))
        if isinstance(w, (QLabel, QAbstractButton)): w.setText(T(w.text()))
        elif isinstance(w, QGroupBox): w.setTitle(T(w.title()))
        elif isinstance(w, QComboBox):
            for i in range(w.count()): w.setItemText(i, T(w.itemText(i)))
        elif isinstance(w, QTabWidget):
            for i in range(w.count()): w.setTabText(i, T(w.tabText(i)))
        elif isinstance(w, QSpinBox): w.setSuffix(T(w.suffix()))

def chk(t, on=False, enabled=True):
    w = QCheckBox(t); w.setChecked(on); w.setEnabled(enabled); return w

def combo(items, edit=False, cur=0):
    w = QComboBox(); w.addItems(items); w.setEditable(edit); w.setCurrentIndex(cur); return w

def box(title, *items):
    g = QGroupBox(title); l = QVBoxLayout(g)
    for i in items: add(l, i)
    return g

def add(layout, i):
    if isinstance(i, str): i = QLabel(i)
    (layout.addLayout if isinstance(i, QLayout) else layout.addWidget)(i)

def row(*items):
    l = QHBoxLayout()
    for i in items: add(l, i) if i is not None else l.addStretch()
    return l

def col(*items):
    l = QVBoxLayout()
    for i in items: add(l, i) if i is not None else l.addStretch()
    return l

def button(t, fn=None):
    b = QPushButton(t)
    if fn: b.clicked.connect(fn)
    else: b.setEnabled(False)
    return b

class Main(QDialog):
    def __init__(self, files):
        super().__init__()
        self.setWindowTitle("Archive name and parameters")
        self.resize(460, 440)
        self.password, self.hide_names = "", False
        self.mc, self.exhaustive = [0, 0, 0], False
        files = [os.path.abspath(f) for f in files]
        self.base = os.path.dirname(files[0]) if files else os.getcwd()
        first = os.path.basename(files[0]) if files else "archivo"
        tabs = QTabWidget()

        # General
        self.name = QLineEdit(os.path.join(self.base, os.path.splitext(first)[0] + ".rar"))
        self.rar, self.zip = QRadioButton("RAR"), QRadioButton("ZIP")
        self.rar.setChecked(True); self.rar.toggled.connect(self.format_changed)
        self.method = combo(["Store", "Fastest", "Fast", "Normal", "Good", "Best"], cur=3)
        self.dic = combo([str(2**n) for n in range(11)], True, 5)
        self.dicu = combo(["KB", "MB", "GB"], cur=1)
        self.vol = combo(["", "10", "100", "700", "4092"], True)
        self.volu = combo(["B", "KB", "MB", "GB"], cur=2)
        self.update = combo(["Add and replace files", "Add and update files", "Freshen existing files only",
                             "Skip existing files", "Synchronize archive contents"])
        self.delete = chk("Delete files after archiving"); self.sfx = chk("Create SFX archive")
        self.solid = chk("Create solid archive"); self.rr = chk("Add recovery record")
        self.test = chk("Test archived files"); self.lock = chk("Lock archive")
        left = col("Profiles", button("Profiles...", self.profiles), box("Archive format", row(self.rar, self.zip)),
                   "Compression method", self.method, "Dictionary size", row(self.dic, self.dicu),
                   "Split to volumes, size", row(self.vol, self.volu), None)
        right = col("Update mode", self.update, box("Archiving options", self.delete, self.sfx, self.solid,
                    self.rr, self.test, self.lock), None, button("Set password...", self.ask_password))
        self.page(tabs, "General", "Archive name", row(self.name, button("Browse...", self.browse)), row(left, right))

        # Advanced
        self.owner = chk("Save file security (owner and group)")
        self.sym = chk("Store symbolic links as links"); self.hard = chk("Store hard links as links")
        self.rrp = QSpinBox(); self.rrp.setRange(1, 100); self.rrp.setValue(3)
        self.rrl, self.rvl = QLabel("percent"), QLabel("recovery volumes")
        self.rv = QSpinBox(); self.pause = chk("Pause after each volume")
        self.after = combo(["Keep PC running", "Turn PC off", "Sleep", "Restart PC"])
        self.bg = chk("Background archiving")
        self.comp = button("Compression...", self.ask_compression)
        self.page(tabs, "Advanced", row(
            col(box("File system options", self.owner, chk("Save file streams", enabled=False), self.sym, self.hard),
                box("Volumes", self.pause, row(self.rv, self.rvl, None))),
            col(box("Recovery record", row(self.rrp, self.rrl, None)), self.comp,
                "When done", self.after, None)),
            box("System", self.bg, chk("Wait if other WinRAR copies are active", enabled=False)))

        # Options
        self.dm = [QRadioButton(t) for t in ("Delete files", "Wipe files")]
        self.dm[0].setChecked(True)
        dmbox = box("Delete mode", *self.dm, chk("Wipe encrypted files", enabled=False)); dmbox.setEnabled(False)
        self.delete.toggled.connect(dmbox.setEnabled)
        self.qo = [QRadioButton(t) for t in ("Do not add", "Add for larger files", "Add for all files")]
        self.qo[1].setChecked(True)
        self.blake = chk("Use BLAKE2 file checksum"); self.ident = chk("Save identical files as references")
        self.orig = chk("Save original archive name and time"); self.extra = QLineEdit()
        self.page(tabs, "Options", row(dmbox, box("Quick open information", *self.qo)),
                  box("Archive features", self.blake, self.ident, self.orig), "Additional switches", self.extra)

        # Files
        self.files = QLineEdit(shlex.join(files)); self.excl = QLineEdit(); self.store = QLineEdit(STORE)
        self.paths = combo(["Store relative paths", "Do not store paths", "Store full paths"])
        self.separate = chk("Put each file to separate archive")
        self.double = chk("Use double extensions for archives", enabled=False)
        self.separate.toggled.connect(self.double.setEnabled)
        self.mail = chk("Send archive by email to"); self.mailto = QLineEdit()
        self.page(tabs, "Files", "Files to add", row(self.files, button("Append...", lambda: self.append(self.files))),
                  "Files to exclude", row(self.excl, button("Append...", lambda: self.append(self.excl))),
                  "Files to store without compression", self.store, "File paths", self.paths,
                  box("Archive", self.separate, self.double,
                      chk("Create separate archives in subfolders", enabled=False), self.mail, self.mailto))

        # Backup
        self.shared = chk("Open shared files"); self.gen = chk("Generate archive name by mask")
        self.mask = QLineEdit("yyyymmddhhmm"); self.ver = chk("Keep previous file versions")
        self.page(tabs, "Backup", box("Backup options",
                  chk("Erase destination disk contents before archiving", enabled=False),
                  chk('Add only files with attribute "Archive" set', enabled=False),
                  chk('Clear attribute "Archive" after compressing', enabled=False),
                  self.shared, row(self.gen, self.mask), self.ver))

        # Time
        self.tm = chk("Store modification time", True); self.tc = chk("Store creation time")
        self.ta = chk("Store last access time"); self.high = chk("High precision time format", True)
        self.keepa = chk("Preserve source files last access time")
        self.when = combo(["Of any time", "Older than", "Newer than", "Modified before", "Modified after"])
        self.whenv = QLineEdit(); self.whenv.setPlaceholderText("7d, 12h  /  AAAAMMDD")
        self.atime = combo(["Current system time", "Original archive time", "Latest file time"])
        self.page(tabs, "Time", box("File time", self.tm, self.tc, self.ta, self.high, self.keepa),
                  box("Files to process", "Include files", row(self.when, self.whenv)),
                  box("Archive time", "Set archive time to", self.atime))

        # Comment
        self.cfile = QLineEdit(); self.ctext = QPlainTextEdit()
        self.page(tabs, "Comment", "Load a comment from the file", row(self.cfile, button("Browse...",
                  lambda: self.cfile.setText(QFileDialog.getOpenFileName(self)[0]))),
                  "Enter a comment manually", self.ctext)

        self.rar_only = [self.comp, self.dic, self.dicu, self.sfx, self.solid, self.rr, self.test, self.lock, self.owner,
                         self.hard, self.blake, self.ident, self.orig, self.store,
                         self.shared, self.gen, self.mask, self.ver, *self.qo,
                         self.tm, self.tc, self.ta, self.high, self.keepa, self.when, self.whenv,
                         self.atime, self.cfile, self.ctext]
        self.rr.toggled.connect(self.sync)
        self.vol.currentTextChanged.connect(self.sync)
        self.sync()
        help_ = lambda: QMessageBox.information(self, T("Help"), T("Run 'rar -?' in a terminal to see the switches."))
        QVBoxLayout(self).addWidget(tabs)
        self.layout().addLayout(row(None, button("OK", self.start), button("Cancel", self.reject),
                                    button("Help", help_)))
        translate(self)
        self.load_profile("default")

    def page(self, tabs, title, *items):
        w = QWidget(); l = QVBoxLayout(w)
        for i in items: add(l, i)
        l.addStretch(); tabs.addTab(w, title)

    def format_changed(self, is_rar):
        for w in self.rar_only: w.setEnabled(is_rar)
        self.sync()
        stem = os.path.splitext(self.name.text())[0]
        self.name.setText(stem + (".rar" if is_rar else ".zip"))

    def has_volumes(self):
        try: return float(self.vol.currentText().replace(",", ".")) > 0
        except ValueError: return False

    def sync(self, *_):
        rar = self.rar.isChecked()
        for w in (self.rrp, self.rrl): w.setEnabled(rar and self.rr.isChecked())
        for w in (self.pause, self.rv, self.rvl): w.setEnabled(rar and self.has_volumes())

    def browse(self):
        f = QFileDialog.getSaveFileName(self, "Archive name", self.name.text())[0]
        if f: self.name.setText(f)

    def append(self, edit):
        new = QFileDialog.getOpenFileNames(self, "Append", self.base)[0]
        if new: edit.setText((edit.text() + " " + shlex.join(new)).strip())

    def ask_password(self):
        d = QDialog(self); d.setWindowTitle("Enter password")
        a, b = QLineEdit(self.password), QLineEdit(self.password)
        show = chk("Show password"); hide = chk("Encrypt file names", self.hide_names, self.rar.isChecked())
        def echo(on):
            for e in (a, b): e.setEchoMode(QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password)
        show.toggled.connect(echo); echo(False)
        def ok():
            if a.text() != b.text():
                return QMessageBox.warning(d, "Error", T("Passwords do not match."))
            self.password, self.hide_names = a.text(), hide.isChecked(); d.accept()
        l = col("Archiving with password", "Enter password", a, "Reenter password for verification", b,
                show, hide, row(None, button("OK", ok), button("Cancel", d.reject)))
        d.setLayout(l); translate(d); d.exec()

    def ask_compression(self):
        d = QDialog(self); d.setWindowTitle("Advanced compression parameters")
        groups, boxes = [], []
        for n, title in enumerate(("Long range search", "Delta compression", "Executable compression")):
            radios = [QRadioButton(t) for t in ("Auto", "Always on", "Disable")]
            radios[self.mc[n]].setChecked(True); groups.append(radios); boxes.append(box(title, *radios))
        exh = chk("Exhaustive search", self.exhaustive)
        def ok():
            self.mc = [next(i for i, b in enumerate(g) if b.isChecked()) for g in groups]
            self.exhaustive = exh.isChecked(); d.accept()
        def default():
            for g in groups: g[0].setChecked(True)
            exh.setChecked(False)
        def info():
            QMessageBox.information(d, T("Help"), T("Run 'rar -?' in a terminal to see the switches."))
        d.setLayout(col(*boxes, exh, row(button("OK", ok), button("Default", default),
                        button("Cancel", d.reject), button("Help", info))))
        translate(d); d.exec()

    def read_profiles(self):
        p = configparser.ConfigParser(interpolation=None)
        try: p.read(PROFILES, encoding="utf-8")
        except configparser.Error:
            QMessageBox.warning(self, "Error", T("Invalid profiles file:") + " " + PROFILES)
            return None
        return p

    def write_profiles(self, p):
        os.makedirs(CFG, exist_ok=True)
        with open(PROFILES, "w", encoding="utf-8") as f: p.write(f)

    def save_profile(self, name=None):
        if not name:
            name, ok = QInputDialog.getText(self, T("Profiles"), T("Profile name:"))
            name = name.strip()
            if not ok or not name or name == "DEFAULT": return
        p = self.read_profiles()
        if p is None: return
        data = {}
        for k in SAVED:
            w = getattr(self, k)
            if isinstance(w, QAbstractButton): data[k] = str(int(w.isChecked()))
            elif isinstance(w, QSpinBox): data[k] = str(w.value())
            elif isinstance(w, QLineEdit): data[k] = w.text()
            else: data[k] = w.currentText() if w.isEditable() else str(w.currentIndex())
        for k in ("dm", "qo"):
            data[k] = str(next(i for i, b in enumerate(getattr(self, k)) if b.isChecked()))
        data["mc"] = "".join(map(str, self.mc)); data["exhaustive"] = str(int(self.exhaustive))
        p[name] = data; self.write_profiles(p)

    def load_profile(self, name):
        p = self.read_profiles()
        if p is None or name not in p: return
        data = p[name]
        try:
            for k in SAVED:
                if k not in data: continue
                w, v = getattr(self, k), data[k]
                if k == "rar": (self.rar if v == "1" else self.zip).setChecked(True)
                elif isinstance(w, QAbstractButton): w.setChecked(v == "1")
                elif isinstance(w, QSpinBox): w.setValue(int(v))
                elif isinstance(w, QLineEdit): w.setText(v)
                elif w.isEditable(): w.setCurrentText(v)
                else: w.setCurrentIndex(int(v))
            for k in ("dm", "qo"):
                if k in data: getattr(self, k)[int(data[k])].setChecked(True)
            self.mc = [int(x) for x in data.get("mc", "000")]
            self.exhaustive = data.get("exhaustive") == "1"
        except (ValueError, IndexError):
            QMessageBox.warning(self, "Error", T("Invalid profiles file:") + " " + PROFILES)

    def delete_profile(self, name):
        p = self.read_profiles()
        if p is not None and p.remove_section(name): self.write_profiles(p)

    def profiles(self):
        p = self.read_profiles()
        if p is None: return
        menu = QMenu(self)
        for n in p.sections():
            menu.addAction(n, lambda n=n: self.load_profile(n))
        menu.addSeparator()
        menu.addAction(T("Save current settings as..."), lambda: self.save_profile())
        menu.addAction(T("Save current settings as default"), lambda: self.save_profile("default"))
        sub = menu.addMenu(T("Delete profile"))
        for n in p.sections():
            sub.addAction(n, lambda n=n: self.delete_profile(n))
        menu.exec(self.cursor().pos())

    def command(self, archive, files):
        mode, excl = self.update.currentIndex(), shlex.split(self.excl.text())
        level = self.method.currentIndex()
        if self.zip.isChecked():
            c = ["zip", "-r", f"-{[0, 1, 3, 6, 7, 9][level]}"]
            c += [[], ["-u"], ["-f"], ["-u"], ["-FS"]][mode]
            if self.delete.isChecked(): c.append("-m")
            if self.sym.isChecked(): c.append("-y")
            if self.paths.currentIndex() == 1: c.append("-j")
            if self.password: c += ["-P", self.password]
            if self.has_volumes():
                c += ["-s", self.vol.currentText() + ["", "k", "m", "g"][self.volu.currentIndex()]]
            c += shlex.split(self.extra.text()) + [archive]
            c += files if self.paths.currentIndex() == 2 else [os.path.relpath(f, self.base) for f in files]
            return c + (["-x", *excl] if excl else [])
        c = ["rar", ["a", "u", "f", "a", "u"][mode], f"-m{level}",
             f"-md{self.dic.currentText()}{self.dicu.currentText()[0].lower()}"]
        if mode == 3: c.append("-o-")
        if mode == 4: c.append("-as")
        flags = [(self.sfx, "-sfx"), (self.solid, "-s"), (self.test, "-t"), (self.lock, "-k"),
                 (self.owner, "-ow"), (self.sym, "-ol"), (self.hard, "-oh"), (self.blake, "-htb"),
                 (self.ident, "-oi"), (self.orig, "-ams"), (self.shared, "-dh"), (self.ver, "-ver"),
                 (self.keepa, "-tsp"), (self.bg, "-ri1")]
        c += [s for w, s in flags if w.isChecked()]
        if self.delete.isChecked(): c.append("-dw" if self.dm[1].isChecked() else "-df")
        if self.rr.isChecked(): c.append(f"-rr{self.rrp.value()}p")
        if self.has_volumes():
            if self.pause.isChecked(): c.append("-vp")
            c.append(f"-v{self.vol.currentText()}{self.volu.currentText()[0].lower()}")
            if self.rv.value(): c.append(f"-rv{self.rv.value()}")
        c += [f"-mc{m}{'+' if v == 1 else '-'}" for m, v in zip("lde", self.mc) if v]
        if self.exhaustive: c.append("-mcx")
        if self.password: c.append(("-hp" if self.hide_names else "-p") + self.password)
        if self.qo[0].isChecked(): c.append("-qo-")
        if self.qo[2].isChecked(): c.append("-qo+")
        if self.store.text().split(): c.append("-ms" + ";".join(self.store.text().split()))
        c += [["-ep1"], ["-ep"], ["-ep2"]][self.paths.currentIndex()]
        c += ["-x" + x for x in excl]
        if self.gen.isChecked(): c.append("-ag" + self.mask.text())
        for w, k in ((self.tm, "m"), (self.tc, "c"), (self.ta, "a")):
            c.append(f"-ts{k}" + (("+" if self.high.isChecked() else "1") if w.isChecked() else "-"))
        if self.when.currentIndex() and self.whenv.text():
            c.append(["", "-to", "-tn", "-tb", "-ta"][self.when.currentIndex()] + self.whenv.text())
        c += [[], ["-tk"], ["-tl"]][self.atime.currentIndex()]
        comment = self.cfile.text()
        if self.ctext.toPlainText():
            with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8") as t:
                t.write(self.ctext.toPlainText())
            comment = t.name; self.temp.append(t.name)
        if comment: c += ["-scfc", "-z" + os.path.abspath(comment)]
        return c + shlex.split(self.extra.text()) + ["--", archive, *files]

    def start(self):
        self.temp = []
        try:
            files = [os.path.join(self.base, f) for f in shlex.split(self.files.text())]
            name = os.path.join(self.base, self.name.text())
            if not files or not self.name.text(): raise ValueError(T("Missing archive name or files."))
            ext = ".rar" if self.rar.isChecked() else ".zip"
            jobs = []
            if self.separate.isChecked():
                for f in files:
                    stem = os.path.basename(f) if self.double.isChecked() else os.path.splitext(os.path.basename(f))[0]
                    jobs.append((os.path.join(os.path.dirname(name), stem + ext), [f]))
                if len({a for a, _ in jobs}) < len(jobs):
                    raise ValueError(T("Duplicate names: enable double extensions."))
            else:
                jobs = [(name, files)]
            queue = [self.command(a, f) for a, f in jobs]
            if not shutil.which(queue[0][0]): raise ValueError(T("Program not found:") + " " + queue[0][0])
        except ValueError as e:
            return QMessageBox.warning(self, "Error", str(e))
        self.run(queue, [a for a, _ in jobs])

    def countdown(self, seconds=20):
        d = QDialog(self); d.setWindowTitle(T("When done"))
        label, left = QLabel(), [seconds]
        cancel = QPushButton(T("Cancel")); cancel.clicked.connect(d.reject)
        d.setLayout(col(label, row(None, cancel)))
        def show():
            label.setText(f"{self.after.currentText()}: {left[0]} s")
        def tick():
            left[0] -= 1; show()
            if left[0] <= 0: d.accept()
        timer = QTimer(d); timer.timeout.connect(tick); timer.start(1000)
        show(); d.resize(300, 100)
        return bool(d.exec())

    def run(self, queue, archives):
        d = QDialog(self); d.setWindowTitle(T("Compressing...")); d.resize(600, 350)
        log = QPlainTextEdit(); log.setReadOnly(True)
        stop = QPushButton(T("Cancel")); stop.clicked.connect(d.reject)
        d.setLayout(col(log, row(None, stop)))
        p = QProcess(d); p.setWorkingDirectory(self.base)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        pending = ""
        def output():
            nonlocal pending
            text = bytes(p.readAll()).decode(errors="replace").replace("\b", "")
            log.moveCursor(log.textCursor().MoveOperation.End); log.insertPlainText(text)
            pending = (pending + text)[-200:]
            if "Create next volume?" in pending:
                pending = ""
                B = QMessageBox.StandardButton
                answer = QMessageBox.question(d, T("Volumes"), T("Create next volume?"),
                                              B.Yes | B.YesToAll | B.No)
                p.write({B.Yes: b"y\n", B.YesToAll: b"a\n"}.get(answer, b"n\n"))
        def next_job():
            c = queue.pop(0); p.start(c[0], c[1:])
            if "-vp" not in c: p.closeWriteChannel()
        def finished(code, status):
            output()
            if code or status != QProcess.ExitStatus.NormalExit:
                d.setWindowTitle(T("Error or warning, code") + f" {code}"); stop.setText(T("Close"))
            elif queue: next_job()
            else: d.accept()
        p.readyRead.connect(output); p.finished.connect(finished); next_job()
        ok = d.exec()
        if p.state() != QProcess.ProcessState.NotRunning: p.kill(); p.waitForFinished()
        for t in self.temp: os.unlink(t)
        if not ok: return
        if self.mail.isChecked():
            # con volúmenes o máscara el nombre final cambia: se adjunta solo si existe
            att = [x for a in archives if os.path.exists(a) for x in ("--attach", a)]
            QProcess.startDetached("xdg-email", att + ([self.mailto.text()] if self.mailto.text() else []))
        action = ["", "poweroff", "suspend", "reboot"][self.after.currentIndex()]
        if action and self.countdown(): QProcess.startDetached("systemctl", [action])
        self.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    load_language()
    app.setStyle("Fusion"); app.setPalette(app.style().standardPalette())
    w = Main(sys.argv[1:]); w.show()
    sys.exit(app.exec())
