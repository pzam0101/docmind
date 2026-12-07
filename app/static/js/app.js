(() => {
try {
  const savedTheme = localStorage.getItem('docmind.theme.v1');
  const savedLanguage = localStorage.getItem('docmind.language.v1');
  document.documentElement.dataset.theme = savedTheme === 'light' ? 'light' : 'dark';
  document.documentElement.lang = savedLanguage === 'fa' ? 'fa' : 'en';
  document.documentElement.dir = savedLanguage === 'fa' ? 'rtl' : 'ltr';
} catch (error) {
  console.warn('Could not restore DocMind appearance preferences:', error);
  document.documentElement.dataset.theme = 'dark';
}
})();

const $=id=>document.getElementById(id);let selectedFile=null,pollTimer=null,conversations=[],activeConversationId=null,chatIsStreaming=false,availableModels=[],selectedModel='',modelsReady=false,modelsLoading=false;
const translations={
  en:{
    pageTitle:"DocMind | Private, Local Document Intelligence",localWorkspace:"Simple / Private / Local",heroTitle:"Your Documents.",heroSubtitle:"Your Knowledge. Your Answers.",heroDescription:"Private. Local. Intelligent. Bring your documents together and turn them into knowledge you can search, explore, and understand.",
    addKnowledge:"01 / Add a PDF",pdfIngestion:"PDF upload",dropPdf:"Drop a PDF here",dropHint:"or click to choose · PDF files only",noFile:"No file selected",uploadIndex:"Upload PDF ↗",processing:"Working",preparing:"Getting ready…",documents:"Documents",indexedChunks:"Text chunks",embeddings:"Embedding model",knowledgeBase:"Your documents",refresh:"Refresh",loadingDocuments:"Loading documents…",
    chatTitle:"02 / Ask your documents",semanticSearch:"Answers from your documents",ollamaModel:"Local AI model",selectLocalModel:"Choose a local Ollama model",refreshModels:"Refresh local models",previousConversations:"Your chats",newChat:"New chat",deleteConversation:"Delete chat",delete:"Delete",chatMessages:"Chat messages",questionPlaceholder:"Ask about your documents…\n\nEnter to send · Shift+Enter for a new line",groundedAnswers:"Answers are based on your documents.",send:"Send ↗",howItWorks:"How DocMind works",localPipeline:"Runs on your own system",extractChunk:"Read & split",extractDescription:"DocMind reads PDF text and splits it into smaller sections.",embedStore:"Make it searchable",embedDescription:"BGE-M3 turns each section into a vector. ChromaDB stores the text, vectors, and source details.",retrieveAnswer:"Find & answer",retrieveDescription:"DocMind finds useful sections and sends them to your chosen Ollama model with their sources.",footer:"DocMind · Your documents. Your system. Your knowledge.",
    themeLight:"Light",themeDark:"Dark",switchToLight:"Switch to light mode",switchToDark:"Switch to dark mode",switchToPersian:"Switch to Persian",switchToEnglish:"Switch to English",themeSaveError:"Could not save your theme preference: {error}",languageSaveError:"Could not save your language preference: {error}",cancel:"Cancel",confirmDeleteTitle:"Confirm deletion",confirmDeleteDocument:"Remove this document and its indexed text?",confirmDeleteChat:"Delete “{title}” and its messages?",
    connecting:"Connecting to Ollama…",ollamaConnected:"Ollama ready",ollamaUnavailable:"Ollama is not connected",configuredModelsMissing:"Configured Ollama model(s) are missing",apiUnavailable:"DocMind is unavailable",modelsLoading:"Loading local models…",loading:"Loading…",noModelsInstalled:"No local models",noModelsHint:"No local Ollama models found. Install one, then refresh.",modelsUnavailable:"Models unavailable",modelsUnavailableHint:"{error} Start Ollama, then refresh the list.",selectedModel:"Using: {model}",savedModelUnavailable:"Saved model “{saved}” is unavailable. Using {model} instead.",
    chatEmpty:"Ask a question about your documents to get started.",responseFailed:"Could not get an answer.",thinking:"Thinking…",searchingDocuments:"Looking through your documents…",fallbackThinking:"Preparing your answer…",writeQuestion:"Enter a question first.",selectInstalledModel:"Choose an installed model before sending.",requestFailed:"Request failed",requestError:"Could not complete the request: {error}",streamUnavailable:"Streaming is not supported in this browser.",streamEnded:"The response ended unexpectedly.",errorPrefix:"Error: {error}",answerEmpty:"No answer was returned. Try asking again.",onlyPdfError:"Please upload a PDF.",fileTooLarge:"This file is larger than the {limit} MB limit.",emptyPdf:"The PDF is empty.",invalidPdfUpload:"This is not a valid PDF.",noTextInPdf:"This PDF has no selectable text. Scanned PDFs are not supported yet.",emptyKnowledgeBase:"No documents yet. Upload a PDF to get started.",noRelevantContext:"No matching text was found in your documents.",invalidModel:"The local model “{model}” is not installed. Refresh the list and choose another model.",noModelsError:"No local Ollama models found. Install one, then refresh.",ollamaUnavailableError:"Ollama is unavailable: {error}",questionEmptyError:"Please enter a question.",documentNotFound:"Document not found.",jobNotFound:"Could not find that job.",retrievalError:"Search failed: {error}",generationError:"Could not generate an answer: {error}",invalidModelList:"Ollama returned an invalid model list.",networkError:"Could not connect to DocMind.",
    invalidPdf:"Please choose a PDF.",uploading:"Uploading…",uploadingPdf:"Uploading PDF…",uploadReceived:"PDF received. Indexing has started.",uploadIndexError:"Could not upload the PDF: {error}",pdfIndexed:"PDF added and ready.",ingestionFailed:"Could not process the PDF: {error}",noDocuments:"No PDFs yet. Add your first document above.",remove:"Remove",chunks:"sections",page:"page",documentRemoved:"Document removed.",ollamaConnectionHint:"Ollama is not responding. Start it, then refresh the model list.",
    historyInvalid:"Saved chat history is invalid.",historyPartial:"Some saved chats could not be loaded.",historyLoadError:"Could not load chat history: {error}",historySaveError:"Could not save chat history: {error}",modelLoadError:"Could not load the selected Ollama model: {error}",modelSaveError:"Could not save the selected model: {error}",modelSelectionLoadError:"Could not load the saved model: {error}",localStorageSaveError:"Could not save the selected model: {error}",
    jobQueued:"PDF received. Waiting to process…",jobExtracting:"Reading PDF text…",jobIndexing:"Adding PDF text to search…",jobIndexed:"{done} of {total} sections ready",jobCompleted:"PDF is ready.",jobFailed:"Could not process the PDF.",jobResuming:"Continuing: {done} done, {pending} left.",upload:"Upload PDF ↗",newChatStatus:"New chat",writeQuestionFirst:"Enter a question first.",deleteDocumentTitle:"Delete document?",deleteChatTitle:"Delete chat?",uploadSuccess:"PDF received. Indexing has started."
  },
  fa:{
    pageTitle:"DocMind | هوشمندی اسناد، خصوصی و محلی",localWorkspace:"ساده / خصوصی / محلی",heroTitle:"اسناد شما.",heroSubtitle:"دانش شما. پاسخ‌های شما.",heroDescription:"خصوصی. محلی. هوشمند. اسناد خود را یک‌جا جمع کنید و به دانشی تبدیل کنید که می‌توانید جست‌وجو، بررسی و درک کنید.",
    addKnowledge:"۰۱ / افزودن PDF",pdfIngestion:"بارگذاری PDF",dropPdf:"یک PDF را اینجا رها کنید",dropHint:"یا برای انتخاب کلیک کنید · فقط فایل PDF",noFile:"فایلی انتخاب نشده",uploadIndex:"بارگذاری PDF ↗",processing:"در حال انجام",preparing:"در حال آماده‌سازی…",documents:"اسناد",indexedChunks:"بخش‌های متنی",embeddings:"مدل بردارسازی",knowledgeBase:"اسناد شما",refresh:"تازه‌سازی",loadingDocuments:"در حال بارگذاری اسناد…",
    chatTitle:"۰۲ / از اسناد خود بپرسید",semanticSearch:"پاسخ از اسناد شما",ollamaModel:"مدل هوش مصنوعی محلی",selectLocalModel:"انتخاب مدل محلی Ollama",refreshModels:"تازه‌سازی مدل‌های محلی",previousConversations:"گفت‌وگوهای شما",newChat:"گفت‌وگوی جدید",deleteConversation:"حذف گفت‌وگو",delete:"حذف",chatMessages:"پیام‌های گفت‌وگو",questionPlaceholder:"درباره اسناد خود بپرسید…\n\nEnter برای ارسال · Shift+Enter برای خط جدید",groundedAnswers:"پاسخ‌ها بر پایه اسناد شما هستند.",send:"ارسال ↗",howItWorks:"DocMind چگونه کار می‌کند",localPipeline:"روی سیستم خودتان اجرا می‌شود",extractChunk:"خواندن و بخش‌بندی",extractDescription:"DocMind متن PDF را می‌خواند و به بخش‌های کوچک‌تر تقسیم می‌کند.",embedStore:"آماده برای جست‌وجو",embedDescription:"BGE-M3 هر بخش را به یک بردار تبدیل می‌کند. ChromaDB متن، بردارها و اطلاعات منبع را نگه می‌دارد.",retrieveAnswer:"یافتن و پاسخ‌دادن",retrieveDescription:"DocMind بخش‌های مفید را پیدا می‌کند و همراه منابع به مدل انتخابی Ollama می‌فرستد.",footer:"DocMind · اسناد شما. سیستم شما. دانش شما.",
    themeLight:"روشن",themeDark:"تاریک",switchToLight:"تغییر به حالت روشن",switchToDark:"تغییر به حالت تاریک",switchToPersian:"تغییر به فارسی",switchToEnglish:"تغییر به انگلیسی",themeSaveError:"ذخیرهٔ پوسته ناموفق بود: {error}",languageSaveError:"ذخیرهٔ زبان ناموفق بود: {error}",cancel:"انصراف",confirmDeleteTitle:"تأیید حذف",confirmDeleteDocument:"این سند و متن نمایه‌شدهٔ آن حذف شود؟",confirmDeleteChat:"گفت‌وگوی «{title}» و پیام‌های آن حذف شود؟",
    connecting:"در حال اتصال به Ollama…",ollamaConnected:"Ollama آماده است",ollamaUnavailable:"Ollama متصل نیست",configuredModelsMissing:"مدل(های) پیکربندی‌شده Ollama نصب نشده‌اند",apiUnavailable:"DocMind در دسترس نیست",modelsLoading:"در حال بارگذاری مدل‌های محلی…",loading:"در حال بارگذاری…",noModelsInstalled:"مدل محلی وجود ندارد",noModelsHint:"مدل محلی Ollama پیدا نشد. مدلی نصب و فهرست را تازه‌سازی کنید.",modelsUnavailable:"مدل‌ها در دسترس نیستند",modelsUnavailableHint:"{error} Ollama را اجرا و فهرست را تازه‌سازی کنید.",selectedModel:"مدل فعال: {model}",savedModelUnavailable:"مدل ذخیره‌شدهٔ «{saved}» در دسترس نیست. به‌جای آن از {model} استفاده می‌شود.",
    chatEmpty:"برای شروع، درباره اسناد خود بپرسید.",responseFailed:"پاسخی دریافت نشد.",thinking:"در حال فکر…",searchingDocuments:"در حال بررسی اسناد شما…",fallbackThinking:"در حال آماده‌سازی پاسخ…",writeQuestion:"ابتدا پرسش خود را بنویسید.",selectInstalledModel:"پیش از ارسال، یک مدل نصب‌شده انتخاب کنید.",requestFailed:"درخواست ناموفق بود",requestError:"انجام درخواست ممکن نشد: {error}",streamUnavailable:"پخش پاسخ در این مرورگر پشتیبانی نمی‌شود.",streamEnded:"پاسخ زودتر از انتظار پایان یافت.",errorPrefix:"خطا: {error}",answerEmpty:"پاسخی دریافت نشد. دوباره بپرسید.",onlyPdfError:"لطفاً فایل PDF بارگذاری کنید.",fileTooLarge:"حجم فایل از سقف {limit} مگابایت بیشتر است.",emptyPdf:"فایل PDF خالی است.",invalidPdfUpload:"این فایل PDF معتبر نیست.",noTextInPdf:"این PDF متن قابل‌انتخاب ندارد. PDFهای اسکن‌شده هنوز پشتیبانی نمی‌شوند.",emptyKnowledgeBase:"هنوز سندی ندارید. برای شروع یک PDF بارگذاری کنید.",noRelevantContext:"متن مرتبطی در اسناد شما پیدا نشد.",invalidModel:"مدل محلی «{model}» نصب نیست. فهرست را تازه‌سازی و مدل دیگری انتخاب کنید.",noModelsError:"مدل محلی Ollama پیدا نشد. مدلی نصب و فهرست را تازه‌سازی کنید.",ollamaUnavailableError:"Ollama در دسترس نیست: {error}",questionEmptyError:"لطفاً پرسشی بنویسید.",documentNotFound:"سند پیدا نشد.",jobNotFound:"این کار پیدا نشد.",retrievalError:"جست‌وجو ناموفق بود: {error}",generationError:"تولید پاسخ ممکن نشد: {error}",invalidModelList:"Ollama فهرست مدل نامعتبری فرستاد.",networkError:"اتصال به DocMind ممکن نشد.",
    invalidPdf:"لطفاً یک فایل PDF انتخاب کنید.",uploading:"در حال بارگذاری…",uploadingPdf:"در حال بارگذاری PDF…",uploadReceived:"فایل PDF دریافت شد؛ نمایه‌سازی آغاز شد.",uploadIndexError:"بارگذاری PDF ناموفق بود: {error}",pdfIndexed:"PDF آماده است.",ingestionFailed:"پردازش PDF ممکن نشد: {error}",noDocuments:"هنوز PDFی ندارید. نخستین سند را از بالا اضافه کنید.",remove:"حذف",chunks:"بخش",page:"صفحه",documentRemoved:"سند حذف شد.",ollamaConnectionHint:"Ollama پاسخ نمی‌دهد. آن را اجرا و فهرست مدل‌ها را تازه‌سازی کنید.",
    historyInvalid:"تاریخچهٔ ذخیره‌شدهٔ گفت‌وگو نامعتبر است.",historyPartial:"برخی از گفت‌وگوهای ذخیره‌شده بارگذاری نشدند.",historyLoadError:"بارگذاری تاریخچه ممکن نشد: {error}",historySaveError:"ذخیرهٔ تاریخچه ممکن نشد: {error}",modelLoadError:"بارگذاری مدل انتخاب‌شده ممکن نشد: {error}",modelSaveError:"ذخیرهٔ مدل انتخاب‌شده ممکن نشد: {error}",modelSelectionLoadError:"خواندن مدل ذخیره‌شده ممکن نشد: {error}",localStorageSaveError:"ذخیرهٔ مدل انتخاب‌شده ممکن نشد: {error}",themeSaveError:"ذخیرهٔ پوسته ممکن نشد: {error}",languageSaveError:"ذخیرهٔ زبان ممکن نشد: {error}",
    jobQueued:"فایل PDF دریافت شد؛ در صف پردازش است…",jobExtracting:"در حال خواندن متن PDF…",jobIndexing:"در حال افزودن متن به جست‌وجو…",jobIndexed:"{done} از {total} بخش آماده شد",jobCompleted:"PDF آماده است.",jobFailed:"پردازش PDF ناموفق بود.",jobResuming:"ادامهٔ کار: {done} انجام شده، {pending} باقی‌مانده.",upload:"بارگذاری PDF ↗",newChatStatus:"گفت‌وگوی جدید",writeQuestionFirst:"ابتدا پرسش خود را بنویسید.",deleteDocumentTitle:"سند حذف شود؟",deleteChatTitle:"گفت‌وگو حذف شود؟",uploadSuccess:"فایل PDF دریافت شد؛ نمایه‌سازی آغاز شد."
  }
};
Object.assign(translations.en,{
  copyResponse:"Copy answer",copied:"Copied!",copyFailed:"Could not copy the answer.",
  responseInfo:"Answer details",inputTokens:"Input tokens",outputTokens:"Output tokens",
  totalTokens:"Total tokens",generationTime:"Generation time",notAvailable:"N/A",
  stopGeneration:"Stop",regenerateResponse:"Regenerate response",
  cancelUpload:"Cancel",uploadCancelled:"Upload cancelled.",
  uploadCancelError:"Could not cancel PDF processing: {error}",
  cancellingUpload:"Cancelling PDF processing…"
});
Object.assign(translations.fa,{
  copyResponse:"کپی پاسخ",copied:"کپی شد!",copyFailed:"کپی پاسخ ممکن نشد.",
  responseInfo:"جزئیات پاسخ",inputTokens:"توکن‌های ورودی",outputTokens:"توکن‌های خروجی",
  totalTokens:"مجموع توکن‌ها",generationTime:"زمان تولید",notAvailable:"N/A",
  stopGeneration:"توقف",regenerateResponse:"تولید دوبارهٔ پاسخ",
  cancelUpload:"لغو",uploadCancelled:"بارگذاری لغو شد.",
  uploadCancelError:"لغو پردازش PDF ممکن نشد: {error}",
  cancellingUpload:"در حال لغو پردازش PDF…"
});
Object.assign(translations.en,{
  outputLimitReached:"The response may be incomplete: the {limit}-token output limit was reached."
});
Object.assign(translations.fa,{
  outputLimitReached:"ممکن است پاسخ ناقص باشد؛ سقف {limit} توکن برای خروجی تکمیل شد."
});
Object.assign(translations.en,{
  thinkingMode:"Thinking",
  thinkingTooltipEnabled:"Thinking mode is ON. Ollama can generate a separate reasoning phase before the answer.",
  thinkingTooltipDisabled:"Thinking mode is OFF. Click to enable the separate reasoning phase.",
  thinkingEnabled:"Thinking mode enabled",thinkingDisabled:"Thinking mode disabled",
  thinkingProcess:"Thinking process"
});
Object.assign(translations.fa,{
  thinkingMode:"تفکر",
  thinkingTooltipEnabled:"حالت تفکر روشن است. Ollama می‌تواند پیش از پاسخ، مرحلهٔ استدلال جداگانه‌ای تولید کند.",
  thinkingTooltipDisabled:"حالت تفکر خاموش است. برای فعال‌کردن مرحلهٔ استدلال کلیک کنید.",
  thinkingEnabled:"حالت تفکر فعال است",thinkingDisabled:"حالت تفکر غیرفعال است",
  thinkingProcess:"فرایند تفکر"
});
Object.assign(translations.en,{
  addKnowledge:"01 / Add a document",pdfIngestion:"Multi-format document upload",
  dropPdf:"Drop a document here",dropHint:"or click to choose · PDF, Office, text, ZIP, or image files",
  extractDescription:"DocMind converts supported documents and splits their text into sections.",
  uploadIndex:"Upload document ↗",upload:"Upload document ↗",
  onlyPdfError:"Please upload a supported document format.",
  unsupportedFile:"Unsupported file type. Choose one of the listed formats.",
  invalidFileType:"The file content does not match its extension.",
  emptyPdf:"The uploaded document is empty.",invalidPdfUpload:"The file content does not match its extension.",
  noTextInPdf:"No text could be extracted. Scanned PDFs and image OCR are not supported.",
  noTextExtracted:"No text could be extracted from this document.",
  imageMetadataNeedsExifTool:"Install local ExifTool to read image metadata. OCR is not enabled.",
  emptyKnowledgeBase:"No documents yet. Upload a document first.",
  uploadingPdf:"Uploading document…",uploadReceived:"Document received. Indexing has started.",
  uploadIndexError:"Could not upload the document: {error}",pdfIndexed:"Document added and ready.",
  ingestionFailed:"Could not process the document: {error}",
  noDocuments:"No documents yet. Add your first document above.",
  jobQueued:"Document received. Waiting to process…",jobExtracting:"Converting document and extracting text…",
  jobIndexing:"Adding document text to search…",jobCompleted:"Document is ready.",
  uploadSuccess:"Document received. Indexing has started.",
  cancellingUpload:"Cancelling document processing…",
  uploadCancelError:"Could not cancel document processing: {error}",
  fileType:"Type",sheet:"sheet",slide:"slide"
});
Object.assign(translations.fa,{
  addKnowledge:"۰۱ / افزودن سند",pdfIngestion:"بارگذاری چندقالبی سند",
  dropPdf:"سند را اینجا رها کنید",dropHint:"یا برای انتخاب کلیک کنید · PDF، آفیس، متن، ZIP یا تصویر",
  extractDescription:"DocMind اسناد پشتیبانی‌شده را تبدیل و متن آن‌ها را بخش‌بندی می‌کند.",
  uploadIndex:"بارگذاری سند ↗",upload:"بارگذاری سند ↗",
  onlyPdfError:"لطفاً یک قالب سند پشتیبانی‌شده بارگذاری کنید.",
  unsupportedFile:"قالب فایل پشتیبانی نمی‌شود. یکی از قالب‌های فهرست‌شده را انتخاب کنید.",
  invalidFileType:"محتوای فایل با پسوند آن مطابقت ندارد.",
  emptyPdf:"سند بارگذاری‌شده خالی است.",invalidPdfUpload:"محتوای فایل با پسوند آن مطابقت ندارد.",
  noTextInPdf:"متنی استخراج نشد. PDF اسکن‌شده و OCR تصویر پشتیبانی نمی‌شود.",
  noTextExtracted:"متنی از این سند استخراج نشد.",
  imageMetadataNeedsExifTool:"برای خواندن فرادادهٔ تصویر، ExifTool محلی را نصب کنید. OCR فعال نیست.",
  emptyKnowledgeBase:"هنوز سندی ندارید. ابتدا یک سند بارگذاری کنید.",
  uploadingPdf:"در حال بارگذاری سند…",uploadReceived:"سند دریافت شد؛ نمایه‌سازی آغاز شد.",
  uploadIndexError:"بارگذاری سند ممکن نشد: {error}",pdfIndexed:"سند آماده است.",
  ingestionFailed:"پردازش سند ممکن نشد: {error}",
  noDocuments:"هنوز سندی ندارید. نخستین سند را از بالا اضافه کنید.",
  jobQueued:"سند دریافت شد؛ در صف پردازش است…",jobExtracting:"در حال تبدیل سند و استخراج متن…",
  jobIndexing:"در حال افزودن متن سند به جست‌وجو…",jobCompleted:"سند آماده است.",
  uploadSuccess:"سند دریافت شد؛ نمایه‌سازی آغاز شد.",
  cancellingUpload:"در حال لغو پردازش سند…",
  uploadCancelError:"لغو پردازش سند ممکن نشد: {error}",
  fileType:"قالب",sheet:"برگه",slide:"اسلاید"
});
let currentLanguage=document.documentElement.lang==='fa'?'fa':'en';
let currentTheme=document.documentElement.dataset.theme==='light'?'light':'dark';
let thinkingMode=true;
let healthState='connecting',modelState='loading',modelLoadError='',savedUnavailableModel='',documentsCache=null,activeToastKey=null,activeToastValues={},uploadActive=false,uploadController=null,uploadRequestId=null,uploadJobId=null,jobPollController=null,latestJob=null,activeAssistantMessage=null,activeAssistantView=null,activeGeneration=null;
const arabicScript=/[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufeff]/u;
const CHAT_STORAGE_KEY='docmind.conversations.v1';
const MODEL_STORAGE_KEY='docmind.selectedModel.v1';
const THEME_STORAGE_KEY='docmind.theme.v1';
const LANGUAGE_STORAGE_KEY='docmind.language.v1';
function t(key,values={}){return(translations[currentLanguage][key]||translations.en[key]||key).replace(/\{(\w+)\}/gu,(_,name)=>values[name]??'')}
function localizedValues(values){return typeof values.error==='string'?{...values,error:translateError(values.error)}:values}
function toast(key,values={}){activeToastKey=key;activeToastValues=values;$('toast').textContent=t(key,localizedValues(values));$('toast').style.display='block';clearTimeout(toast.timer);toast.timer=setTimeout(()=>{$('toast').style.display='none';activeToastKey=null},3600)}
function renderHealth(){const health=$('health');health.querySelector('.dot').classList.toggle('ok',healthState==='connected');$('health-text').textContent=t(healthState==='connecting'?'connecting':healthState==='connected'?'ollamaConnected':healthState==='unavailable'?'ollamaUnavailable':healthState==='modelsUnavailable'?'configuredModelsMissing':'apiUnavailable')}
function renderModelStatus(){const status=$('model-status'),select=$('model-select');status.classList.toggle('error',modelState==='empty'||modelState==='error');if(modelState==='loading'){status.textContent=t('modelsLoading');select.replaceChildren(new Option(t('loading'),''));return}if(modelState==='empty'){status.textContent=t('noModelsHint');select.replaceChildren(new Option(t('noModelsInstalled'),''));return}if(modelState==='error'){status.textContent=t('modelsUnavailableHint',{error:translateError(modelLoadError)});select.replaceChildren(new Option(t('modelsUnavailable'),''));return}status.textContent=savedUnavailableModel?t('savedModelUnavailable',{saved:savedUnavailableModel,model:selectedModel}):t('selectedModel',{model:selectedModel})}
function updatePreferenceControls(){const themeButton=$('theme-toggle'),languageButton=$('language-toggle'),targetTheme=currentTheme==='dark'?'light':'dark';$('theme-icon').textContent=targetTheme==='light'?'☀':'☾';$('theme-label').textContent=t(targetTheme==='light'?'themeLight':'themeDark');themeButton.setAttribute('aria-label',t(targetTheme==='light'?'switchToLight':'switchToDark'));languageButton.textContent=currentLanguage==='en'?'FA':'EN';languageButton.setAttribute('aria-label',t(currentLanguage==='en'?'switchToPersian':'switchToEnglish'));updateThinkingToggle()}
function updateThinkingToggle(){const button=$('thinking-toggle');button.classList.toggle('is-enabled',thinkingMode);button.setAttribute('aria-pressed',String(thinkingMode));button.setAttribute('aria-label',t(thinkingMode?'thinkingEnabled':'thinkingDisabled'));button.title=t(thinkingMode?'thinkingTooltipEnabled':'thinkingTooltipDisabled')}
function updateFaviconForTheme(){const variant=currentTheme==='light'?'#light':'',href=`/static/favicon.svg${variant}`;$('app-favicon').href=href;$('brand-logo').src=href}
function applyLanguage(){
  document.documentElement.lang=currentLanguage;
  document.documentElement.dir=currentLanguage==='fa'?'rtl':'ltr';
  document.title=t('pageTitle');
  document.querySelectorAll('[data-i18n]').forEach(element=>{element.textContent=t(element.dataset.i18n)});
  document.querySelectorAll('[data-i18n-placeholder]').forEach(element=>{element.placeholder=t(element.dataset.i18nPlaceholder)});
  document.querySelectorAll('[data-i18n-aria-label]').forEach(element=>{element.setAttribute('aria-label',t(element.dataset.i18nAriaLabel))});
  renderSelectedFile();
  $('question').lang=currentLanguage;updatePreferenceControls();renderHealth();renderModelStatus();
  if(conversations.length){
    renderConversation();
    if(chatIsStreaming&&activeAssistantMessage){
      activeAssistantView=createMessageView(activeAssistantMessage);
      if(activeGeneration)activeGeneration.view=activeAssistantView;
      $('chat-messages').append(activeAssistantView.row);
      $('chat-messages').scrollTop=$('chat-messages').scrollHeight
    }
  }
  if(documentsCache)renderDocuments(documentsCache);
  if(uploadActive)$('upload').textContent=t('uploading');
  if(latestJob)renderJob(latestJob);
  if(activeToastKey)$('toast').textContent=t(activeToastKey,localizedValues(activeToastValues));
  if($('confirm-dialog').open)updateConfirmLanguage()
}
function setTheme(theme){currentTheme=theme;document.documentElement.dataset.theme=theme;updateFaviconForTheme();try{localStorage.setItem(THEME_STORAGE_KEY,theme)}catch(error){console.error('Could not save theme preference:',error);toast('themeSaveError',{error:error.message})}updatePreferenceControls()}
function setLanguage(language){currentLanguage=language;try{localStorage.setItem(LANGUAGE_STORAGE_KEY,language)}catch(error){console.error('Could not save language preference:',error);toast('languageSaveError',{error:error.message})}applyLanguage()}
function translateError(message){if(message.startsWith("Local ExifTool is required"))return t('imageMetadataNeedsExifTool');const exact={"Only PDF files are accepted.":"onlyPdfError","Unsupported file format. Upload a supported document type.":"unsupportedFile","The uploaded file content does not match its document extension.":"invalidFileType","The uploaded document is empty.":"emptyPdf","The uploaded file is not a valid PDF.":"invalidPdfUpload","The uploaded file is not a valid JPEG image.":"invalidFileType","The uploaded file is not a valid PNG image.":"invalidFileType","The uploaded file is not valid JSON.":"invalidFileType","The uploaded file is not valid XML.":"invalidFileType","The uploaded archive or Office document is invalid.":"invalidFileType","The uploaded archive exceeds safe processing limits.":"invalidFileType","No text could be extracted from this document.":"noTextExtracted","Your knowledge base is empty. Upload a document first.":"emptyKnowledgeBase","No relevant context was found.":"noRelevantContext","No local Ollama models are installed. Install a model and refresh the list.":"noModelsError","Question cannot be empty.":"questionEmptyError","Document not found.":"documentNotFound","Job not found.":"jobNotFound","The model returned an empty answer after retrying without thinking.":"answerEmpty","Ollama returned an invalid model list.":"invalidModelList"};if(exact[message])return t(exact[message]);if(message.startsWith("No text could be extracted. Scanned PDFs"))return t('noTextInPdf');let match=message.match(/^File exceeds the (\d+) MB upload limit\.$/);if(match)return t('fileTooLarge',{limit:match[1]});match=message.match(/^Model ['“](.+?)['”] is not installed locally\..*$/);if(match)return t('invalidModel',{model:match[1]});match=message.match(/^Ollama is unavailable: (.*)$/);if(match)return t('ollamaUnavailableError',{error:match[1]});match=message.match(/^(Retrieval|Generation) failed: (.*)$/);if(match)return t(match[1]==='Retrieval'?'retrievalError':'generationError',{error:match[2]});if(message==='Failed to fetch'||message==='NetworkError when attempting to fetch resource.')return t('networkError');return message}
function translateServerMessage(message){if(message==='Thinking did not produce an answer; generating the final response.')return t('fallbackThinking');if(message==='Converting document and extracting text…')return t('jobExtracting');if(message==='Document indexed successfully.')return t('jobCompleted');if(message==='Cancelling document processing…')return t('cancellingUpload');if(message==='Document processing was cancelled.')return t('uploadCancelled');const resume=message.match(/^Resuming: (\d+) already indexed, (\d+) remaining\.$/);if(resume)return t('jobResuming',{done:resume[1],pending:resume[2]});const indexed=message.match(/^Indexed (\d+) \/ (\d+) chunks$/);if(indexed)return t('jobIndexed',{done:indexed[1],total:indexed[2]});return translateError(message)}
function localizeJobMessage(message){return translateServerMessage(message)}
function localizeJobStatus(status){const keys={queued:'jobQueued',extracting:'jobExtracting',indexing:'jobIndexing',completed:'jobCompleted',failed:'jobFailed',cancelling:'cancellingUpload',cancelled:'uploadCancelled'};return t(keys[status]||'processing')}
function updateTextLanguage(element,text=element.value??element.textContent??''){element.lang=arabicScript.test(text)?'fa':'en'}
let confirmContext=null;
function updateConfirmLanguage(){if(!confirmContext)return;$('confirm-title').textContent=t(confirmContext.titleKey);$('confirm-message').textContent=t(confirmContext.messageKey,confirmContext.values)}
function showConfirm(messageKey,values={},titleKey='confirmDeleteTitle'){return new Promise(resolve=>{const dialog=$('confirm-dialog');confirmContext={messageKey,values,titleKey};updateConfirmLanguage();let settled=false;const finish=result=>{if(settled)return;settled=true;confirmContext=null;dialog.close();resolve(result)};$('confirm-cancel').onclick=()=>finish(false);$('confirm-ok').onclick=()=>finish(true);dialog.addEventListener('cancel',event=>{event.preventDefault();finish(false)},{once:true});dialog.showModal()})}
function isValidConversation(value){return value&&typeof value.id==='string'&&typeof value.title==='string'&&Array.isArray(value.messages)&&value.messages.every(message=>message&&['user','assistant'].includes(message.role)&&typeof message.content==='string')}
function loadConversations(){try{const saved=localStorage.getItem(CHAT_STORAGE_KEY);if(!saved)return[];const parsed=JSON.parse(saved);if(!Array.isArray(parsed))throw new Error(t('historyInvalid'));const valid=parsed.filter(isValidConversation);if(valid.length!==parsed.length)toast('historyPartial');return valid}catch(e){console.error('Could not load chat history:',e);toast('historyLoadError',{error:e.message});return[]}}
function saveConversations(){try{localStorage.setItem(CHAT_STORAGE_KEY,JSON.stringify(conversations.filter(conversation=>conversation.messages.length)))}catch(e){console.error('Could not save chat history:',e);toast('historySaveError',{error:e.message})}}
function readSelectedModel(){try{return localStorage.getItem(MODEL_STORAGE_KEY)||''}catch(e){console.error('Could not load selected Ollama model:',e);toast('modelSelectionLoadError',{error:e.message});return''}}
function saveSelectedModel(model){try{localStorage.setItem(MODEL_STORAGE_KEY,model)}catch(e){console.error('Could not save selected Ollama model:',e);toast('modelSaveError',{error:e.message})}}
function createConversation(){const now=new Date().toISOString(),id=globalThis.crypto?.randomUUID?.()||`${Date.now()}-${Math.random().toString(36).slice(2)}`;return{id,title:'New chat',messages:[],createdAt:now,updatedAt:now}}
function currentConversation(){return conversations.find(conversation=>conversation.id===activeConversationId)}
function renderConversationList(){const select=$('chat-history');select.replaceChildren();for(const conversation of conversations){const option=document.createElement('option');option.value=conversation.id;option.textContent=conversation.title==='New chat'?t('newChat'):conversation.title;option.dir='auto';updateTextLanguage(option,option.textContent);select.append(option)}select.value=activeConversationId||'';$('delete-chat').disabled=!activeConversationId}
function renderInlineMarkdown(parent,text){
  const pattern=/\*\*([\s\S]+?)\*\*|`([^`\n]+)`/gu;
  let start=0,match;
  while((match=pattern.exec(text))){
    parent.append(document.createTextNode(text.slice(start,match.index)));
    const element=document.createElement(match[1]!==undefined?'strong':'code');
    element.textContent=match[1]??match[2];
    parent.append(element);
    start=pattern.lastIndex;
  }
  parent.append(document.createTextNode(text.slice(start)));
}
function splitMarkdownTableRow(line){
  const trimmed=line.trim().replace(/^\|/u,'').replace(/\|$/u,'');
  const cells=[];let cell='',escaped=false;
  for(const character of trimmed){
    if(character==='|'&&!escaped){cells.push(cell.trim());cell='';continue}
    if(character==='\\'&&!escaped){escaped=true;cell+=character;continue}
    escaped=false;cell+=character;
  }
  cells.push(cell.trim());
  return cells.map(value=>value.replace(/\\\|/gu,'|'));
}
function isMarkdownTableSeparator(line){return/^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/u.test(line)}
function renderMarkdownTable(parent,headerLine,rows){
  const wrapper=document.createElement('div');wrapper.className='markdown-table-wrap';
  const table=document.createElement('table'),thead=document.createElement('thead'),header=document.createElement('tr');
  for(const value of splitMarkdownTableRow(headerLine)){const cell=document.createElement('th');cell.scope='col';renderInlineMarkdown(cell,value);header.append(cell)}
  thead.append(header);table.append(thead);
  const body=document.createElement('tbody');
  for(const rowText of rows){const row=document.createElement('tr');for(const value of splitMarkdownTableRow(rowText)){const cell=document.createElement('td');renderInlineMarkdown(cell,value);row.append(cell)}body.append(row)}
  table.append(body);wrapper.append(table);parent.append(wrapper);
}
function markdownListItem(line){
  const match=line.match(/^([ \t]*)(\p{Decimal_Number}+[.)]|[-+*])\s+(.+)$/u);
  return match?{indent:match[1].replace(/\t/gu,'    ').length,ordered:/^\p{Decimal_Number}/u.test(match[2]),text:match[3]}:null;
}
function renderMarkdownList(parent,lines,startIndex,indent,ordered){
  const list=document.createElement('ul');
  let index=startIndex,currentItem=null;
  while(index<lines.length){
    if(!lines[index].trim()){
      let nextIndex=index+1;
      while(nextIndex<lines.length&&!lines[nextIndex].trim())nextIndex++;
      const nextItem=markdownListItem(lines[nextIndex]||'');
      if(!nextItem)break;
      if(nextItem.indent===indent&&nextItem.ordered===ordered){index=nextIndex;continue}
      if(nextItem.indent>indent&&currentItem){index=nextIndex;continue}
      break;
    }
    const item=markdownListItem(lines[index]);
    if(item&&item.indent>indent&&currentItem){
      index=renderMarkdownList(currentItem,lines,index,item.indent,item.ordered);
      continue;
    }
    if(!item||item.indent!==indent||item.ordered!==ordered)break;
    currentItem=document.createElement('li');
    renderInlineMarkdown(currentItem,item.text);
    list.append(currentItem);
    index++;
  }
  parent.append(list);
  return index;
}
function renderMarkdown(content,text){
  content.replaceChildren();content.classList.add('markdown-content');
  const lines=text.replace(/\r\n?/gu,'\n').split('\n');
  let index=0,paragraph=[];
  const flushParagraph=()=>{if(!paragraph.length)return;const block=document.createElement('p');paragraph.forEach((line,lineIndex)=>{if(lineIndex)block.append(document.createElement('br'));renderInlineMarkdown(block,line)});content.append(block);paragraph=[]};
  while(index<lines.length){
    const line=lines[index];
    if(!line.trim()){flushParagraph();index++;continue}
    if(/^\s{0,3}```/u.test(line)){
      flushParagraph();const firstFence=line.match(/^\s{0,3}```\s*([^\s`]*)/u),codeLines=[];index++;
      while(index<lines.length&&!/^\s{0,3}```\s*$/u.test(lines[index]))codeLines.push(lines[index++]);
      if(index<lines.length)index++;
      const pre=document.createElement('pre'),code=document.createElement('code');
      if(firstFence?.[1])code.className=`language-${firstFence[1].replace(/[^a-zA-Z0-9_-]/gu,'')}`;
      code.textContent=codeLines.join('\n');pre.append(code);content.append(pre);continue;
    }
    const heading=line.match(/^\s{0,3}(#{1,3})\s+(.+?)\s*#*\s*$/u);
    if(heading){flushParagraph();const block=document.createElement(`h${heading[1].length}`);renderInlineMarkdown(block,heading[2]);content.append(block);index++;continue}
    if(index+1<lines.length&&line.includes('|')&&isMarkdownTableSeparator(lines[index+1])){
      flushParagraph();const rows=[];index+=2;
      while(index<lines.length&&lines[index].trim()&&lines[index].includes('|'))rows.push(lines[index++]);
      renderMarkdownTable(content,line,rows);continue;
    }
    const listItem=markdownListItem(line);
    if(listItem&&listItem.indent<=3){
      flushParagraph();index=renderMarkdownList(content,lines,index,listItem.indent,listItem.ordered);continue;
    }
    paragraph.push(line);index++;
  }
  flushParagraph();
}
function renderMessageContent(content,message){
  if(message.role==='assistant')renderMarkdown(content,message.content);
  else{content.classList.remove('markdown-content');content.textContent=message.content}
  content.dir='auto';updateTextLanguage(content,message.content);
}
function renderResponseInfo(tooltip,message){
  tooltip.replaceChildren();
  const numberFormat=new Intl.NumberFormat(currentLanguage==='fa'?'fa-IR':'en-US');
  const rows=[
    [t('inputTokens'),Number.isInteger(message.input_tokens)?numberFormat.format(message.input_tokens):t('notAvailable')],
    [t('outputTokens'),Number.isInteger(message.output_tokens)?numberFormat.format(message.output_tokens):t('notAvailable')],
    [t('totalTokens'),Number.isInteger(message.total_tokens)?numberFormat.format(message.total_tokens):t('notAvailable')],
    [t('generationTime'),Number.isFinite(message.generation_time_seconds)?`${message.generation_time_seconds.toFixed(2)} s`:t('notAvailable')]
  ];
  for(const [label,value] of rows){const row=document.createElement('div'),name=document.createElement('span'),content=document.createElement('span');name.textContent=label;content.textContent=value;row.append(name,content);tooltip.append(row)}
  tooltip.dir=currentLanguage==='fa'?'rtl':'ltr';
}
function responseTextForCopy(root){
  const serialize=(node,depth=0)=>{
    if(node.nodeType===Node.TEXT_NODE)return node.nodeValue||'';
    if(node.nodeType!==Node.ELEMENT_NODE)return'';
    const tag=node.tagName.toLowerCase();
    if(tag==='br')return'\n';
    if(tag==='pre')return`${node.textContent||''}\n\n`;
    if(tag==='ul'||tag==='ol')return`${Array.from(node.children,child=>`${'  '.repeat(depth)}• ${serialize(child,depth+1).trim()}`).join('\n')}\n\n`;
    if(tag==='li')return Array.from(node.childNodes,child=>`${child.nodeType===Node.ELEMENT_NODE&&['ul','ol'].includes(child.tagName.toLowerCase())?'\n':''}${serialize(child,depth)}`).join('');
    if(tag==='table')return`${Array.from(node.rows,row=>Array.from(row.cells,cell=>serialize(cell).trim()).join(' | ')).join('\n')}\n\n`;
    const text=Array.from(node.childNodes,child=>serialize(child,depth)).join('');
    return/^h[1-6]$|^(p|blockquote|pre|table)$/u.test(tag)?`${text.trim()}\n\n`:text
  };
  return serialize(root).trim()
}
function createThinkingSection(bubble,content,text){
  const details=document.createElement('details');details.className='thinking-details';
  const summary=document.createElement('summary');summary.textContent=t('thinkingProcess');
  const thinkingContent=document.createElement('div');thinkingContent.className='thinking-content';thinkingContent.textContent=text;thinkingContent.dir='auto';updateTextLanguage(thinkingContent,text);
  details.append(summary,thinkingContent);bubble.insertBefore(details,content.nextSibling);
  return{details,content:thinkingContent}
}
function updateThinkingContent(view,message){
  if(!view.thinkingDetails){
    const section=createThinkingSection(view.bubble,view.content,message.thinking);
    view.thinkingDetails=section.details;view.thinkingContent=section.content
  }else{
    view.thinkingContent.textContent=message.thinking;
    view.thinkingContent.dir='auto';updateTextLanguage(view.thinkingContent,message.thinking)
  }
}
function createMessageView(message){
  const row=document.createElement('div');row.className=`chat-message ${message.role}`;row.dir='ltr';
  const bubble=document.createElement('div');bubble.className='chat-bubble';
  const content=document.createElement('div');content.className='chat-content';renderMessageContent(content,message);bubble.append(content);
  let thinkingDetails=null,thinkingContent=null;
  if(message.role==='assistant'&&message.thinking){
    const section=createThinkingSection(bubble,content,message.thinking);
    thinkingDetails=section.details;thinkingContent=section.content
  }
  let status=null,copyButton=null,infoButton=null,regenerateButton=null,tooltip=null,infoContainer=null;
  if(message.status==='streaming'||message.status==='error'){
    status=document.createElement('div');status.className=`chat-status${message.status==='error'?' error':''}`;
    const error=(message.error||message.statusMessage||'').replace(/^Error: /,'');
    status.textContent=message.status==='error'?t('errorPrefix',localizedValues({error:error||t('responseFailed')})):message.statusMessageKey?t(message.statusMessageKey):translateServerMessage(message.statusMessage||t('thinking'));
    bubble.append(status)
  }
  if(message.role==='assistant'&&message.sources?.length){
    const sourceList=document.createElement('div');sourceList.className='chat-sources';
    for(const source of message.sources){const chip=document.createElement('span');chip.className='chat-source';chip.dir='auto';chip.textContent=`▤ ${source.filename} · ${t('page')} ${new Intl.NumberFormat(currentLanguage==='fa'?'fa-IR':'en-US').format(source.page)}`;updateTextLanguage(chip,chip.textContent);sourceList.append(chip)}
    bubble.append(sourceList)
  }
  if(message.role==='assistant'){
    const actions=document.createElement('div');actions.className='chat-actions';
    copyButton=document.createElement('button');copyButton.type='button';copyButton.className='chat-action chat-copy';copyButton.textContent='⧉';copyButton.setAttribute('aria-label',t('copyResponse'));copyButton.title=t('copyResponse');
    copyButton.addEventListener('click',async()=>{
      try{await navigator.clipboard.writeText(responseTextForCopy(content));copyButton.textContent=t('copied');copyButton.setAttribute('aria-label',t('copied'));copyButton.title=t('copied');setTimeout(()=>{if(copyButton.isConnected){copyButton.textContent='⧉';copyButton.setAttribute('aria-label',t('copyResponse'));copyButton.title=t('copyResponse')}},1500)}
      catch(error){console.error('Could not copy response:',error);toast('copyFailed')}
    });
    infoContainer=document.createElement('div');infoContainer.className='chat-info';
    infoButton=document.createElement('button');infoButton.type='button';infoButton.className='chat-action';infoButton.textContent='ⓘ';infoButton.setAttribute('aria-label',t('responseInfo'));infoButton.title=t('responseInfo');infoButton.setAttribute('aria-expanded','false');
    tooltip=document.createElement('div');tooltip.className='chat-info-tooltip';tooltip.id=`response-info-${globalThis.crypto?.randomUUID?.()||Date.now()}`;tooltip.setAttribute('role','tooltip');
    infoButton.setAttribute('aria-describedby',tooltip.id);
    infoButton.addEventListener('click',()=>{const open=infoContainer.classList.toggle('is-open');infoButton.setAttribute('aria-expanded',String(open))});
    renderResponseInfo(tooltip,message);infoContainer.append(infoButton,tooltip);actions.append(copyButton,infoContainer);
    const conversation=currentConversation(),latestAssistant=conversation?.messages.filter(item=>item.role==='assistant').at(-1);
    if(message===latestAssistant&&message.status!=='streaming'){
      regenerateButton=document.createElement('button');regenerateButton.type='button';regenerateButton.className='chat-action chat-regenerate';regenerateButton.textContent='↻';regenerateButton.setAttribute('aria-label',t('regenerateResponse'));regenerateButton.title=t('regenerateResponse');
      regenerateButton.addEventListener('click',()=>regenerateResponse(message));actions.append(regenerateButton)
    }
    bubble.append(actions)
  }
  row.append(bubble);return{row,bubble,content,status,copyButton,infoButton,regenerateButton,infoContainer,tooltip,thinkingDetails,thinkingContent}
}
function renderConversation(){const container=$('chat-messages');container.replaceChildren();const conversation=currentConversation();if(!conversation||!conversation.messages.length){const empty=document.createElement('div');empty.className='chat-empty';empty.textContent=t('chatEmpty');container.append(empty)}else for(const message of conversation.messages)container.append(createMessageView(message).row);container.scrollTop=container.scrollHeight;renderConversationList()}
function persistConversation(conversation){conversation.updatedAt=new Date().toISOString();conversations.sort((a,b)=>Date.parse(b.updatedAt)-Date.parse(a.updatedAt));saveConversations();renderConversationList()}
function titleFromQuestion(question){const title=question.replace(/\s+/gu,' ').trim(),characters=Array.from(title);return characters.length>48?`${characters.slice(0,47).join('')}…`:title}
function updateChatControls(){const disabled=chatIsStreaming;$('chat-history').disabled=disabled;$('new-chat').disabled=disabled;$('delete-chat').disabled=disabled||!activeConversationId;$('question').disabled=disabled;$('ask').disabled=disabled||!modelsReady||!selectedModel;$('ask').hidden=disabled;$('thinking-toggle').disabled=disabled;$('stop-generation').hidden=!disabled;$('model-select').disabled=disabled||!modelsReady;$('refresh-models').disabled=disabled||modelsLoading}
function renderSelectedFile(){
  const filename=$('filename');
  if(selectedFile){
    const extension=selectedFile.name.split('.').pop().toLowerCase();
    filename.textContent=`${selectedFile.name} · .${extension} · ${(selectedFile.size/1024/1024).toFixed(1)} MB`;
    filename.classList.add('selected');
    filename.lang=arabicScript.test(selectedFile.name)?'fa':'en'
  }else{
    filename.textContent=t('noFile');
    filename.classList.remove('selected');
    filename.removeAttribute('lang')
  }
  $('upload').disabled=uploadActive||Boolean(uploadJobId)||!selectedFile
}
const supportedExtensions=new Set(['pdf','docx','pptx','xlsx','csv','html','htm','json','xml','zip','jpg','jpeg','png']);
function setFile(f){if(!f)return;const extension=f.name.split('.').pop().toLowerCase();if(!f.name.includes('.')||!supportedExtensions.has(extension)){toast('unsupportedFile');return}selectedFile=f;renderSelectedFile()}
$('file').addEventListener('change',e=>setFile(e.target.files[0]));
const drop=$('drop');drop.addEventListener('dragover',e=>{e.preventDefault();drop.classList.add('drag')});drop.addEventListener('dragleave',()=>drop.classList.remove('drag'));drop.addEventListener('drop',e=>{e.preventDefault();drop.classList.remove('drag');setFile(e.dataTransfer.files[0])});
async function api(url,opts={}){const r=await fetch(url,opts);let data={};try{data=await r.json()}catch{}if(!r.ok)throw new Error(data.detail||`Request failed (${r.status})`);return data}
async function loadModels(){if(chatIsStreaming||modelsLoading)return;modelsLoading=true;modelsReady=false;modelState='loading';updateChatControls();renderModelStatus();try{const result=await api('/api/models');if(!Array.isArray(result.models))throw new Error('Ollama returned an invalid model list.');availableModels=[...new Set(result.models.filter(model=>typeof model==='string'&&model))];if(!availableModels.length){selectedModel='';savedUnavailableModel='';modelState='empty';return}const savedModel=readSelectedModel(),preferred=savedModel||result.default_model;selectedModel=availableModels.includes(preferred)?preferred:(availableModels.includes(result.default_model)?result.default_model:availableModels[0]);savedUnavailableModel=savedModel&&!availableModels.includes(savedModel)?savedModel:'';const select=$('model-select');select.replaceChildren();for(const model of availableModels){const option=document.createElement('option');option.value=model;option.textContent=model;option.dir='ltr';select.append(option)}select.value=selectedModel;saveSelectedModel(selectedModel);modelState='selected'}catch(e){availableModels=[];selectedModel='';modelLoadError=e.message;modelState='error'}finally{modelsLoading=false;modelsReady=availableModels.length>0;renderModelStatus();updateChatControls()}}
$('question').addEventListener('input',()=>updateTextLanguage($('question')));
function renderDocuments(data){const docs=data.documents;$('doccount').textContent=new Intl.NumberFormat(currentLanguage==='fa'?'fa-IR':'en-US').format(docs.length);$('chunkcount').textContent=new Intl.NumberFormat(currentLanguage==='fa'?'fa-IR':'en-US').format(data.total_chunks);$('documents').innerHTML=docs.length?docs.map(x=>`<div class="doc"><div><div class="docname" dir="auto">▤ ${esc(x.filename)}</div><div class="docmeta" dir="auto">${t('fileType')}: ${esc(x.document_type||'')} · ${new Intl.NumberFormat(currentLanguage==='fa'?'fa-IR':'en-US').format(x.chunks)} ${t('chunks')} · ${x.file_hash.slice(0,12)}…</div></div><button class="delete" data-hash="${x.file_hash}">${t('remove')}</button></div>`).join(''):`<div class="empty">${t('noDocuments')}</div>`;document.querySelectorAll('.delete').forEach(button=>button.onclick=async()=>{if(!await showConfirm('confirmDeleteDocument',{},'deleteDocumentTitle'))return;try{await api('/api/documents/'+button.dataset.hash,{method:'DELETE'});toast('documentRemoved');await refreshDocs()}catch(error){toast('requestError',{error:error.message})}})}
async function refreshDocs(){try{documentsCache=await api('/api/documents');renderDocuments(documentsCache)}catch(error){toast('requestError',{error:error.message})}}
function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
async function health(){try{const h=await api('/api/health'),previous=healthState;healthState=!h.ollama_connected?'unavailable':h.embedding_model_available===false||h.llm_model_available===false?'modelsUnavailable':'connected';$('modelname').textContent=h.embedding_model;renderHealth();if(!h.ollama_connected&&previous!=='unavailable')toast('ollamaConnectionHint')}catch(error){healthState='apiUnavailable';renderHealth()}}
function renderJob(job){const percent=job.total?Math.round(job.completed/job.total*100):0;$('percent').textContent=`${new Intl.NumberFormat(currentLanguage==='fa'?'fa-IR':'en-US').format(percent)}%`;$('progress').style.width=`${percent}%`;$('jobtitle').textContent=localizeJobStatus(job.status);$('jobmsg').textContent=localizeJobMessage(job.message)}
$('upload').onclick=async()=>{
  if(!selectedFile||uploadActive||uploadJobId)return;
  const controller=new AbortController(),form=new FormData();
  uploadController=controller;uploadRequestId=crypto.randomUUID();latestJob=null;uploadActive=true;$('upload').disabled=true;$('upload').textContent=t('uploading');$('cancel-upload').hidden=false;
  $('job').style.display='block';$('jobmsg').textContent=t('uploadingPdf');$('jobtitle').textContent=selectedFile.name;
  form.append('file',selectedFile);
  try{
    const job=await api('/api/upload',{method:'POST',headers:{'X-Upload-ID':uploadRequestId},body:form,signal:controller.signal});
    if(controller.signal.aborted)return;
    uploadJobId=job.job_id;uploadRequestId=null;uploadActive=false;toast('uploadReceived');pollJob(job.job_id);
  }catch(error){
    if(error.name!=='AbortError'){uploadRequestId=null;toast('requestError',{error:error.message});$('jobmsg').textContent=t('requestError',{error:error.message});$('upload').disabled=!selectedFile;$('cancel-upload').hidden=true}
  }finally{
    if(uploadController===controller){uploadController=null;uploadActive=false;$('upload').textContent=t('uploadIndex')}
  }
};
async function cancelUpload(){
  if(!uploadActive&&!uploadJobId)return;
  const id=uploadJobId||uploadRequestId,controller=uploadController;
  uploadActive=false;uploadController=null;uploadRequestId=null;uploadJobId=null;clearInterval(pollTimer);pollTimer=null;
  jobPollController?.abort();jobPollController=null;controller?.abort();
  $('cancel-upload').hidden=true;$('job').style.display='none';$('progress').style.width='0%';$('percent').textContent='0%';$('upload').textContent=t('uploadIndex');$('upload').disabled=!selectedFile;
  try{
    if(id){
      const job=await api(`/api/jobs/${encodeURIComponent(id)}`,{method:'DELETE'});
      if(job.status==='completed'){toast('pdfIndexed');selectedFile=null;$('filename').textContent=t('noFile');$('filename').classList.remove('selected');$('upload').disabled=true;await refreshDocs();return}
      if(job.status==='failed')throw new Error(job.message);
    }
    toast('uploadCancelled');
  }catch(error){toast('uploadCancelError',{error:error.message})}
}
async function pollJob(id){
  clearInterval(pollTimer);uploadJobId=id;$('cancel-upload').hidden=false;
  const poll=async()=>{
    const controller=new AbortController();jobPollController=controller;
    try{
      latestJob=await api(`/api/jobs/${encodeURIComponent(id)}`,{signal:controller.signal});renderJob(latestJob);
      if(['completed','failed','cancelled'].includes(latestJob.status)){
        clearInterval(pollTimer);pollTimer=null;uploadJobId=null;jobPollController=null;$('cancel-upload').hidden=true;
        if(latestJob.status==='completed'){toast('pdfIndexed');selectedFile=null;$('filename').textContent=t('noFile');$('filename').classList.remove('selected');$('upload').disabled=true;refreshDocs()}
        else if(latestJob.status==='failed'){toast('ingestionFailed',{error:latestJob.message});$('upload').disabled=!selectedFile}
        else{$('upload').disabled=!selectedFile}
      }
    }catch(error){
      if(error.name==='AbortError')return;
      clearInterval(pollTimer);pollTimer=null;uploadJobId=null;$('cancel-upload').hidden=true;$('upload').disabled=!selectedFile;toast('requestError',{error:error.message})
    }finally{if(jobPollController===controller)jobPollController=null}
  };
  await poll();
  if(uploadJobId===id&&latestJob&&!['completed','failed','cancelled'].includes(latestJob.status))pollTimer=setInterval(poll,1300)
}
$('cancel-upload').onclick=cancelUpload;
function beginConversation(){const conversation=createConversation();conversations.unshift(conversation);activeConversationId=conversation.id;saveConversations();renderConversation();$('question').value='';updateTextLanguage($('question'))}
async function deleteConversation(){const conversation=currentConversation();if(!conversation)return;if(!await showConfirm('confirmDeleteChat',{title:conversation.title},'deleteChatTitle'))return;conversations=conversations.filter(item=>item.id!==conversation.id);if(!conversations.length)conversations.push(createConversation());activeConversationId=conversations[0].id;saveConversations();renderConversation()}
function renderSources(bubble,sources){bubble.querySelector('.chat-sources')?.remove();if(!sources.length)return;const sourceList=document.createElement('div');sourceList.className='chat-sources';for(const source of sources){const locations=[];if(source.page!=null)locations.push(`${t('page')} ${new Intl.NumberFormat(currentLanguage==='fa'?'fa-IR':'en-US').format(source.page)}`);if(source.sheet_name)locations.push(`${t('sheet')} ${source.sheet_name}`);if(source.slide_number!=null)locations.push(`${t('slide')} ${new Intl.NumberFormat(currentLanguage==='fa'?'fa-IR':'en-US').format(source.slide_number)}`);const chip=document.createElement('span');chip.className='chat-source';chip.dir='auto';chip.textContent=`▤ ${source.filename}${locations.length?` · ${locations.join(' · ')}`:''}`;updateTextLanguage(chip,chip.textContent);sourceList.append(chip)}bubble.append(sourceList)}
function historyForRequest(conversation){return conversation.messages.filter(message=>message.role==='user'||(message.role==='assistant'&&message.status!=='error')).filter(message=>message.content.trim()).slice(-12).map(message=>({role:message.role,content:Array.from(message.content).slice(-8000).join('')}))}
function saveAssistantMessage(generation){
  if(generation.saved)return;
  generation.saved=true;
  if(Number.isInteger(generation.messageIndex))generation.conversation.messages[generation.messageIndex]=generation.message;
  else generation.conversation.messages.push(generation.message);
  generation.message.createdAt=new Date().toISOString();
  persistConversation(generation.conversation)
}
function stopGeneration(){
  const generation=activeGeneration;
  if(!generation||generation.stopped)return;
  generation.stopped=true;
  generation.controller.abort();
  generation.reader?.cancel().catch(()=>{});
  if(generation.startedAt!==null)generation.message.generation_time_seconds=(performance.now()-generation.startedAt)/1000;
  generation.message.status='stopped';
  saveAssistantMessage(generation);
  if(activeGeneration===generation){
    activeGeneration=null;activeAssistantMessage=null;activeAssistantView=null;chatIsStreaming=false;
    renderConversation();updateChatControls();$('ask').textContent=t('send');$('question').focus()
  }
}
async function askQuestion(){
  const question=$('question').value.trim();if(!question){toast('writeQuestion');return}
  if(!modelsReady||!selectedModel){toast('selectInstalledModel');return}
  const conversation=currentConversation();if(!conversation)return;
  const history=historyForRequest(conversation),userMessage={role:'user',content:question};
  conversation.messages.push(userMessage);
  if(!conversation.messages.some(message=>message.role==='user'&&message!==userMessage))conversation.title=titleFromQuestion(question);
  persistConversation(conversation);renderConversation();
  $('question').value='';updateTextLanguage($('question'));
  await generateResponse(question,conversation,history);
}
async function regenerateResponse(message){
  if(chatIsStreaming||!modelsReady||!selectedModel)return;
  const conversation=currentConversation(),messageIndex=conversation?.messages.indexOf(message)??-1;
  if(messageIndex<0)return;
  let userIndex=messageIndex-1;
  while(userIndex>=0&&conversation.messages[userIndex].role!=='user')userIndex--;
  if(userIndex<0)return;
  const history=historyForRequest({messages:conversation.messages.slice(0,userIndex)});
  await generateResponse(conversation.messages[userIndex].content,conversation,history,messageIndex);
}
async function generateResponse(question,conversation,history,messageIndex=null){
  const assistantMessage={role:'assistant',content:'',thinking:'',sources:[],status:'streaming',statusMessageKey:'searchingDocuments'};
  const generation={id:Symbol('generation'),controller:new AbortController(),conversation,message:assistantMessage,messageIndex,reader:null,view:null,startedAt:null,stopped:false,saved:false};
  if(Number.isInteger(messageIndex))conversation.messages[messageIndex]=assistantMessage;
  activeGeneration=generation;activeAssistantMessage=assistantMessage;
  activeAssistantView=createMessageView(assistantMessage);generation.view=activeAssistantView;
  if(!Number.isInteger(messageIndex))$('chat-messages').append(activeAssistantView.row);
  else $('chat-messages').children[messageIndex]?.replaceWith(activeAssistantView.row);
  $('chat-messages').scrollTop=$('chat-messages').scrollHeight;
  chatIsStreaming=true;updateChatControls();$('ask').textContent=t('thinking');
  let finished=false;
  try{
    const response=await fetch('/api/ask/stream',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question,history,model:selectedModel,thinking:thinkingMode}),signal:generation.controller.signal});
    if(generation.stopped)return;
    if(!response.ok){let data={};try{data=await response.json()}catch{}throw new Error(data.detail||`${t('requestFailed')} (${response.status})`)}
    if(!response.body)throw new Error(t('streamUnavailable'));
    const reader=response.body.getReader(),parser=new DocMindSSE.Parser();generation.reader=reader;
    const receive=event=>{
      if(generation.stopped)return;
      const view=activeGeneration===generation?activeAssistantView:generation.view;
      if(event.type==='sources'){assistantMessage.sources=Array.isArray(event.sources)?event.sources:[];renderSources(view.bubble,assistantMessage)}
      else if(event.type==='generation_started')generation.startedAt=performance.now();
      else if(event.type==='status'){assistantMessage.statusMessage=event.message;assistantMessage.statusMessageKey=null;if(view.status)view.status.textContent=translateServerMessage(event.message)}
      else if(event.type==='token'){
        assistantMessage.content=DocMindSSE.appendToken(assistantMessage.content,event.text);
        if(!event.text)return;
        renderMessageContent(view.content,assistantMessage);
        view.status?.remove();view.status=null;
      }else if(event.type==='thinking'){
        if(typeof event.text!=='string')throw new Error('Received an invalid thinking event.');
        assistantMessage.thinking+=event.text;
        if(event.text)updateThinkingContent(view,assistantMessage);
      }else if(event.type==='metadata'){
        assistantMessage.input_tokens=event.input_tokens??null;assistantMessage.output_tokens=event.output_tokens??null;assistantMessage.total_tokens=event.total_tokens??null;
        assistantMessage.generation_time_seconds=Number.isFinite(event.generation_time_seconds)?event.generation_time_seconds:null;
        renderResponseInfo(view.tooltip,assistantMessage)
      }else if(event.type==='error'){
        if(event.code==='token_limit')throw new Error(t('outputLimitReached',{limit:event.limit}));
        if(event.code==='incomplete_stream')throw new Error(t('streamEnded'));
        throw new Error(event.message);
      }
      else if(event.type==='done')finished=true;
    };
    try{
      while(true){
        const {value,done}=await reader.read();
        for(const event of parser.push(value,done))receive(event);
        if(done)break;
      }
      if(!generation.stopped&&!finished)throw new Error(t('streamEnded'));
    }finally{generation.reader=null;reader.releaseLock()}
    if(generation.stopped)return;
    assistantMessage.status='complete';saveAssistantMessage(generation);renderConversation()
  }catch(error){
    if(generation.stopped||error.name==='AbortError')return;
    assistantMessage.status='error';assistantMessage.error=error.message;
    const failedView=createMessageView(assistantMessage);generation.view.row.replaceWith(failedView.row);generation.view=failedView;
    if(activeGeneration===generation)activeAssistantView=failedView;
    saveAssistantMessage(generation);renderConversation()
  }finally{
    if(activeGeneration===generation){chatIsStreaming=false;activeGeneration=null;activeAssistantMessage=null;activeAssistantView=null;updateChatControls();$('ask').textContent=t('send');$('question').focus()}
  }
}
$('theme-toggle').onclick=()=>setTheme(currentTheme==='dark'?'light':'dark');
$('language-toggle').onclick=()=>setLanguage(currentLanguage==='en'?'fa':'en');
$('ask').onclick=askQuestion;
$('thinking-toggle').onclick=()=>{thinkingMode=!thinkingMode;updateThinkingToggle()};
$('stop-generation').onclick=stopGeneration;
$('question').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('ask').click()}});
$('chat-history').addEventListener('change',e=>{activeConversationId=e.target.value;renderConversation()});
$('model-select').addEventListener('change',e=>{const model=e.target.value;if(!availableModels.includes(model))return;selectedModel=model;savedUnavailableModel='';saveSelectedModel(model);modelState='selected';renderModelStatus();updateChatControls()});
$('refresh-models').onclick=loadModels;
$('new-chat').onclick=beginConversation;
$('delete-chat').onclick=deleteConversation;
$('refresh').onclick=refreshDocs;
conversations=loadConversations();
if(!conversations.length)conversations.push(createConversation());
activeConversationId=conversations[0].id;
renderConversation();updateChatControls();applyLanguage();updateFaviconForTheme();
loadModels();health();refreshDocs();setInterval(health,15000);
