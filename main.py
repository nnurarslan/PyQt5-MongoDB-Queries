"""Öğrenci Sorgulama Sistemi – PyQt5, Qt Designer ve MongoDB."""
import sys
import re
from pathlib import Path
from PyQt5 import uic
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QTableWidgetItem, QMessageBox, QHeaderView
)
from pymongo.errors import PyMongoError
from database import collection


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        yol = Path(__file__).parent / "ui" / "main.ui"
        uic.loadUi(str(yol), self)

        self.tblOgrenciler.setColumnCount(5)
        self.tblOgrenciler.setHorizontalHeaderLabels(
            ["No", "Ad Soyad", "Bölüm", "Sınıf", "Not"]
        )
        self.tblOgrenciler.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        # Sinyal-slot bağlantıları hazır.
        self.btnSorgula.clicked.connect(self.sorgula)
        self.btnTum.clicked.connect(lambda: self.listele({}))
        self.btnTemizle.clicked.connect(self.temizle)

        # İlk açılışta bütün kayıtları göster.
        self.listele({})

    def sorgula(self):
        """Arayüzde seçilen değerlerden dinamik filtre oluştur."""
        filtre = {}

        no = self.txtNo.text().strip()
        ad = self.txtAd.text().strip()
        if no:
            filtre["ogr_no"] = no
        if ad:
            filtre["ad_soyad"] = {
                "$regex": re.escape(ad),
                "$options": "i"
            }

        bolum = self.cmbBolum.currentText()
        sinif = self.cmbSinif.currentText()
        if bolum != "Tümü":
            filtre["bolum"] = bolum
        if sinif != "Tümü":
            filtre["sinif"] = int(sinif)

        alt = self.spinMin.value()
        ust = self.spinMax.value()
        if alt > ust:
            QMessageBox.warning(
                self, "Hata", "Minimum not maksimumdan büyük!"
            )
            return

        filtre["not"] = {"$gte": alt, "$lte": ust}
        sirala = self.cmbSirala.currentText()
        self.listele(filtre, sirala)

    def listele(self, filtre, sirala="Numara artan"):
        """MongoDB sorgusunu çalıştır, sonucu tabloya aktar ve sayacı güncelle."""
        try:
            cursor = collection.find(filtre, {"_id": 0})
            print(cursor)

            if sirala == "Not artan":
                cursor = cursor.sort([("not", 1), ("ogr_no", 1)])
            elif sirala in ("Not azalan", "En yüksek 5"):
                cursor = cursor.sort([("not", -1), ("ogr_no", 1)])
            else:
                cursor = cursor.sort("ogr_no", 1)

            if sirala == "En yüksek 5":
                cursor = cursor.limit(5)

            kayitlar = list(cursor)
            toplam = collection.count_documents(filtre)

        except PyMongoError as hata:
            QMessageBox.critical(self, "MongoDB", str(hata))
            return

        alanlar = ["ogr_no", "ad_soyad", "bolum", "sinif", "not"]
        self.tblOgrenciler.setRowCount(len(kayitlar))

        for i, belge in enumerate(kayitlar):
            for j, alan in enumerate(alanlar):
                hucre = QTableWidgetItem(str(belge.get(alan, "")))
                self.tblOgrenciler.setItem(i, j, hucre)

        self.lblSayac.setText(
            f"Gösterilen: {len(kayitlar)} / Eşleşen: {toplam}"
        )

    def temizle(self):
        """Filtreleri başlangıç durumuna getir ve tüm kayıtları göster."""
        self.txtNo.clear()
        self.txtAd.clear()
        self.cmbBolum.setCurrentIndex(0)
        self.cmbSinif.setCurrentIndex(0)
        self.cmbSirala.setCurrentIndex(0)
        self.spinMin.setValue(0)
        self.spinMax.setValue(100)
        self.listele({})


if __name__ == "__main__":
    app = QApplication(sys.argv)
    pencere = MainWindow()
    pencere.show()
    sys.exit(app.exec_())
