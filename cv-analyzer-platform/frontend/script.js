document.addEventListener('DOMContentLoaded', () => {
  console.log('✅ script.js yüklendi!');

  const form = document.getElementById('cvUploadForm');
  const fileInput = document.getElementById('cvFile');
  const resultDiv = document.getElementById('result');

  form.addEventListener('submit', async (e) => {
    e.preventDefault(); // Sayfanın yeniden yüklenmesini engelle

    console.log('📤 Form gönderiliyor...');
    const file = fileInput.files[0];
    console.log('📄 Seçilen dosya:', file);

    // Dosya seçilmemişse uyarı göster
    if (!file) {
      resultDiv.innerHTML = '<p style="color:red;">❗ Lütfen bir dosya seçin.</p>';
      return;
    }

    // FormData oluştur
    const formData = new FormData();
    formData.append('cvFile', file);

    try {
      // Backend'e istek gönder
      const response = await fetch('http://127.0.0.1:5000/upload', {
        method: 'POST',
        body: formData
      });

      // Cevap alınıyor
      const result = await response.json();
      console.log('✅ Sunucudan gelen yanıt:', result);

      // Sayfaya sonucu yaz
      resultDiv.innerHTML = `
        <div style="border: 1px solid #ccc; padding: 15px; background: #f9f9f9; border-radius: 8px; margin-top: 20px;">
          <h3 style="color: green;">✅ ${result.message}</h3>
          <p><strong>📄 Dosya:</strong> ${result.filename}</p>
          <p><strong>📜 İçerik (ilk 500 karakter):</strong></p>
          <div style="background:#fff; padding: 10px; border:1px dashed #aaa; white-space: pre-wrap; max-height:200px; overflow:auto;">${result.content}</div>
          <p><strong>🛠️ Öneriler:</strong></p>
          <ul style="list-style-type: '🔎 '; padding-left: 20px;">
            ${result.suggestions.map(s => `<li>${s}</li>`).join('')}
          </ul>
        </div>
      `;

    } catch (error) {
      console.error('⛔ İstek hatası:', error);
      resultDiv.innerHTML = '<p style="color:red;">⚠️ Yükleme sırasında bir hata oluştu. Sunucu açık mı?</p>';
    }
  });
});
