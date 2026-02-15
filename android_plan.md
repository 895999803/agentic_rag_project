# Agentic RAG Android App 实现计划

## 📋 项目概述

将现有的 Agentic RAG 论文推荐系统重构为 Android 移动应用，支持多 LLM 后端灵活切换。

---

## 🎯 核心设计原则

1. **LLM 后端抽象**：支持 OpenRouter / 国内API / 本地模型切换
2. **纯本地存储**：数据保存在手机本地数据库
3. **双 PDF 来源**：用户手动导入 + arXiv 在线搜索
4. **轻量级向量检索**：SQLite 存储向量，计算余弦相似度

---

## 🛠️ 技术栈

### 开发工具

| 工具 | 说明 | 备注 |
|------|------|------|
| **Android Studio** | 官方 IDE | 下载地址：developer.android.com |
| **JDK 17** | Java开发工具包 | Android Studio **自带**，无需单独安装 |
| **Gradle 8.x** | 构建工具 | 自动管理依赖、编译、打包 |
| **AGP 8.x** | Android Gradle Plugin | Android专用构建插件（基于Gradle） |
| **Kotlin 1.9.x** | 开发语言 | Android官方首选语言 |

---

## ❓ 常见问题解答

### Q1: JDK需要单独安装吗？

**不需要！** Android Studio **自带 OpenJDK 17**，安装后直接可以使用。

### Q2: Gradle是什么？

**Gradle = 构建工具**，类似 Python 的 `pip` + `make`：
- **依赖管理**：自动下载第三方库
- **编译构建**：将代码编译成 APK
- **代码检查**：运行测试、静态分析
- **打包发布**：生成可安装的 APK 文件

### Q3: AGP是什么？

**AGP = Android Gradle Plugin**，是 Gradle 的 Android 专用插件：
```
Gradle (基础构建工具)
    └── AGP (Android专用插件)
            └── 负责编译Android代码、生成APK
```

### Q4: Kotlin和Java有什么区别？

**Kotlin 是 Android 官方推荐语言**，比 Java 更现代：

| 特性 | Java | Kotlin |
|------|------|--------|
| **空安全** | 可能空指针异常 | `String?` 可空类型，自动处理 |
| **语法** | 冗长 | 简洁，代码量减少约40% |
| **扩展函数** | 不支持 | 支持，灵活扩展类功能 |
| **协程** | 复杂callback | 原生支持异步，代码更简洁 |
| **互操作性** | - | 完美兼容 Java，可混用 |
| **官方态度** | 支持 | **首选推荐** |

**代码对比示例**：

```java
// Java - 空指针检查
String name = null;
if (name != null) {
    System.out.println(name.length());
}
```

```kotlin
// Kotlin - 空安全操作符
val name: String? = null
println(name?.length)  // 自动处理空值，输出 null
```

**结论**：新 Android 项目直接用 Kotlin，无需学习 Java

### Q5: 开发环境需要安装什么？

**只需安装 Android Studio 一个软件！**

安装 Android Studio 后，内置包含：
- ✅ JDK 17
- ✅ Gradle
- ✅ Android SDK
- ✅ Kotlin 编译器
- ✅ 模拟器

**下一步**：下载 Android Studio → 安装 → 创建项目 → 开始开发

### 前端界面

| 技术 | 用途 |
|------|------|
| **Jetpack Compose** | 声明式 UI 框架 |
| **Material 3** | 设计系统 |
| **Navigation Compose** | 页面导航 |
| **ViewModel + StateFlow** | 状态管理 |
| **Retrofit + OkHttp** | HTTP 网络请求 |
| **Coil** | 图片加载 |
| **Chrome Custom Tabs** | 打开论文链接 |

### 数据存储

| 技术 | 用途 |
|------|------|
| **Room (SQLite)** | 结构化数据存储 |
| **DataStore** | 用户偏好配置 |
| **SQLite + BLOB** | 向量数据存储 |
| **内部存储** | PDF 文件存储 |

### AI/ML

| 技术 | 用途 |
|------|------|
| **ONNX Runtime** | 本地 embedding 模型推理 |
| **Transformers.js** | NLP 模型（可选） |
| **Retrofit** | LLM API 调用 |

### arXiv

| 技术 | 用途 |
|------|------|
| **arXiv API** | 论文搜索（可直接访问） |
| **PyMuPDF (Android版)** | PDF 解析 |

---

## 🏗️ 项目架构

```
agentic_rag_android/
├── app/
│   ├── src/
│   │   ├── main/
│   │   │   ├── java/com/agenticrag/
│   │   │   │   ├── data/
│   │   │   │   │   ├── local/
│   │   │   │   │   │   ├── dao/          # Room DAO
│   │   │   │   │   │   ├── database/     # Room Database
│   │   │   │   │   │   ├── datastore/   # DataStore
│   │   │   │   │   │   └── vector/       # 向量存储
│   │   │   │   │   ├── remote/
│   │   │   │   │   │   ├── api/          # Retrofit API
│   │   │   │   │   │   ├── llm/          # LLM 实现
│   │   │   │   │   │   │   ├── openrouter/
│   │   │   │   │   │   │   ├── domestic/
│   │   │   │   │   │   │   └── local/
│   │   │   │   │   │   └── arxiv/        # arXiv API
│   │   │   │   │   └── repository/       # 数据仓库
│   │   │   │   ├── domain/
│   │   │   │   │   ├── model/            # 业务实体
│   │   │   │   │   ├── repository/       # 仓库接口
│   │   │   │   │   └── usecase/          # 用例
│   │   │   │   ├── presentation/
│   │   │   │   │   ├── ui/
│   │   │   │   │   │   ├── screens/      # 页面
│   │   │   │   │   │   ├── components/   # 组件
│   │   │   │   │   │   └── theme/        # 主题
│   │   │   │   │   ├── viewmodel/        # ViewModel
│   │   │   │   │   └── navigation/       # 导航
│   │   │   │   ├── di/                   # 依赖注入
│   │   │   │   └── util/                  # 工具类
│   │   │   ├── res/                       # 资源文件
│   │   │   └── AndroidManifest.xml
│   │   └── test/                          # 测试
│   └── build.gradle.kts
├── gradle/
│   └── wrapper/
├── build.gradle.kts
└── settings.gradle.kts
```

---

## 📦 依赖配置 (build.gradle.kts)

```kotlin
// app/build.gradle.kts
plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("com.google.dagger.hilt.android")
    id("com.google.devtools.ksp")
}

android {
    namespace = "com.agenticrag"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.agenticrag"
        minSdk = 26
        targetSdk = 34
        versionCode = 1
        versionName = "1.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }
}

dependencies {
    // Core Android
    implementation("androidx.core:core-ktx:1.12.0")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.7.0")
    implementation("androidx.activity:activity-compose:1.8.2")

    // Compose
    implementation(platform("androidx.compose:compose-bom:2024.02.00"))
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-graphics")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.7.0")
    implementation("androidx.navigation:navigation-compose:2.7.7")

    // Room
    implementation("androidx.room:room-runtime:2.6.1")
    implementation("androidx.room:room-ktx:2.6.1")
    ksp("androidx.room:room-compiler:2.6.1")

    // DataStore
    implementation("androidx.datastore:datastore-preferences:1.0.0")

    // Network
    implementation("com.squareup.retrofit2:retrofit:2.9.0")
    implementation("com.squareup.retrofit2:converter-gson:2.9.0")
    implementation("com.squareup.okhttp3:okhttp:4.12.0")
    implementation("com.squareup.okhttp3:logging-interceptor:4.12.0")

    // Coroutines
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.7.3")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.7.3")

    // Hilt
    implementation("com.google.dagger:hilt-android:2.50")
    ksp("com.google.dagger:hilt-android-compiler:2.50")
    implementation("androidx.hilt:hilt-navigation-compose:1.1.0")

    // ONNX Runtime (本地embedding)
    implementation("com.microsoft.onnxruntime:onnxruntime-android:1.17.0")

    // PDF
    implementation("com.tom-roush:pdfbox-android:2.0.27.0")

    // JSON
    implementation("com.google.code.gson:gson:2.10.1")

    // Coil (图片)
    implementation("io.coil-kt:coil-compose:2.5.0")

    // Testing
    testImplementation("junit:junit:4.13.2")
    androidTestImplementation("androidx.test.ext:junit:1.1.5")
    androidTestImplementation("androidx.test.espresso:espresso-core:3.5.1")
}
```

---

## 🔌 核心模块设计

### 1. LLM 后端抽象

#### LLMProvider 接口
```kotlin
interface LLMProvider {
    suspend fun chat(messages: List<Message>): String
    fun getProviderType(): LLMType
    fun isConfigured(): Boolean
}

enum class LLMType {
    OPEN_ROUTER,
    ZHIPU,      // 智谱AI
    BAIDU,      // 百度文心
    TONGYI,     // 阿里通义
    LOCAL       // 本地模型（未来扩展）
}
```

#### OpenRouter 实现
```kotlin
class OpenRouterProvider @Inject constructor(
    private val api: OpenRouterApi,
    private val config: DataStore<Preferences>
) : LLMProvider {

    override suspend fun chat(messages: List<Message>): String {
        val apiKey = config.getDataStoreValue("openrouter_api_key")
        val request = ChatRequest(
            model = "anthropic/claude-3-haiku:free",
            messages = messages,
            temperature = 0.7
        )
        return api.chat("Bearer $apiKey", request)
    }
}
```

#### 智谱AI 实现
```kotlin
class ZhiPuProvider @Inject constructor(
    private val api: ZhiPuApi,
    private val config: DataStore<Preferences>
) : LLMProvider {

    override suspend fun chat(messages: List<Message>): String {
        val apiKey = config.getDataStoreValue("zhipu_api_key")
        val request = ZhiPuChatRequest(
            model = "glm-4",
            messages = messages.map { it.toZhiPuMessage() }
        )
        return api.chat(apiKey, request)
    }
}
```

#### LLM 工厂
```kotlin
@Singleton
class LLMFactory @Inject constructor(
    private val openRouter: OpenRouterProvider,
    private val zhiPu: ZhiPuProvider,
    private val baidu: BaiduProvider,
    private val tongyi: TongyiProvider
) {
    fun getProvider(type: LLMType): LLMProvider {
        return when (type) {
            LLMType.OPEN_ROUTER -> openRouter
            LLMType.ZHIPU -> zhiPu
            LLMType.BAIDU -> baidu
            LLMType.TONGYI -> tongyi
            LLMType.LOCAL -> throw NotImplementedError()
        }
    }
}
```

---

### 2. Room 数据库设计

#### Paper 实体
```kotlin
@Entity(tableName = "papers")
data class Paper(
    @PrimaryKey val id: String,
    val title: String,
    val authors: String,
    val abstract: String,
    val categories: String, // JSON array as string
    val publishDate: String,
    val pdfPath: String?,   // 本地PDF路径
    val summary: String?,   // AI生成的摘要
    val embedding: String?, // JSON array as string (简化版向量)
    val createdAt: Long = System.currentTimeMillis(),
    val updatedAt: Long = System.currentTimeMillis()
)
```

#### DAO
```kotlin
@Dao
interface PaperDao {
    @Query("SELECT * FROM papers ORDER BY createdAt DESC")
    fun getAllPapers(): Flow<List<Paper>>

    @Query("SELECT * FROM papers WHERE id = :id")
    suspend fun getPaperById(id: String): Paper?

    @Query("SELECT * FROM papers WHERE title LIKE '%' || :query || '%' OR abstract LIKE '%' || :query || '%'")
    suspend fun searchPapers(query: String): List<Paper>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertPaper(paper: Paper)

    @Delete
    suspend fun deletePaper(paper: Paper)

    @Query("DELETE FROM papers WHERE id = :id")
    suspend fun deletePaperById(id: String)
}
```

#### Database
```kotlin
@Database(
    entities = [Paper::class],
    version = 1,
    exportSchema = false
)
abstract class AppDatabase : RoomDatabase() {
    abstract fun paperDao(): PaperDao
}
```

---

### 3. 向量检索（简化版）

#### 向量存储
```kotlin
class VectorStore(private val context: Context) {

    private val db = Room.databaseBuilder(
        context.applicationContext,
        AppDatabase::class.java, "vectors.db"
    ).build()

    // 存储向量
    suspend fun storeVector(paperId: String, vector: List<Float>) {
        val json = Gson().toJson(vector)
        db.vectorDao().insert(Vector(paperId, json))
    }

    // 检索相似论文（暴力计算余弦相似度）
    suspend fun searchSimilar(queryVector: List<Float>, topK: Int = 5): List<VectorSearchResult> {
        val allVectors = db.vectorDao().getAllVectors()
        val results = allVectors.map { vectorData ->
            val storedVector = Gson().fromJson(vectorData.embedding, Array<Float>::class.java).toList()
            val similarity = cosineSimilarity(queryVector, storedVector)
            VectorSearchResult(vectorData.paperId, similarity)
        }
        return results.sortedByDescending { it.similarity }.take(topK)
    }

    private fun cosineSimilarity(a: List<Float>, b: List<Float>): Float {
        // 余弦相似度计算
    }
}
```

---

### 4. Embedding 服务

```kotlin
class EmbeddingService @Inject constructor(
    private val context: Context
) {

    private val model: OnnxRuntimeModule? = null

    suspend fun createEmbedding(text: String): List<Float> {
        // 使用 ONNX Runtime 运行本地 embedding 模型
        // 模型：paraphrase-multilingual-MiniLM-L12-v2 (384维)
    }

    suspend fun createPaperEmbeddings(paper: Paper): PaperEmbeddings {
        val titleEmbedding = createEmbedding(paper.title)
        val abstractEmbedding = createEmbedding(paper.abstract)
        val combinedEmbedding = createEmbedding("${paper.title} ${paper.abstract}")

        return PaperEmbeddings(
            paperId = paper.id,
            titleEmbedding = titleEmbedding,
            abstractEmbedding = abstractEmbedding,
            combinedEmbedding = combinedEmbedding
        )
    }
}
```

---

### 5. arXiv API

```kotlin
interface ArxivApi {
    @GET("search")
    suspend fun search(
        @Query("search_query") query: String,
        @Query("start") start: Int = 0,
        @Query("max_results") maxResults: Int = 10,
        @Query("sortBy") sortBy: String = "relevance",
        @Query("sortOrder") sortOrder: String = "descending"
    ): ArxivSearchResponse
}

data class ArxivSearchResponse(
    @XmlName("entry") val entries: List<ArxivEntry>?
)

data class ArxivEntry(
    val id: String,
    val title: String,
    val summary: String,
    @XmlName("author") val authors: List<Author>,
    @XmlName("category") val categories: List<Category>,
    val published: String,
    val pdfUrl: String
)
```

---

### 6. PDF 处理

```kotlin
class PDFProcessor(private val context: Context) {

    suspend fun extractPaperInfo(pdfPath: String): PaperInfo? {
        return try {
            val pdfBox = PDFBox(context)
            val document = pdfBox.load(pdfPath)

            PaperInfo(
                title = document.title ?: "Unknown Title",
                abstract = document.summary ?: "",
                authors = document.authors?.joinToString(", ") ?: "Unknown Authors"
            )
        } catch (e: Exception) {
            null
        }
    }

    fun savePdfToLocal(uri: Uri, paperId: String): String? {
        // 保存PDF到内部存储
    }
}
```

---

### 7. RAG 系统（Android 版）

```kotlin
class RAGSystem @Inject constructor(
    private val paperDao: PaperDao,
    private val embeddingService: EmbeddingService,
    private val vectorStore: VectorStore,
    private val llmProvider: LLMProvider
) {

    suspend fun searchPapers(query: String, topK: Int = 5): List<Paper> {
        // 1. 创建查询 embedding
        val queryEmbedding = embeddingService.createEmbedding(query)

        // 2. 向量检索
        val similarIds = vectorStore.searchSimilar(queryEmbedding, topK)

        // 3. 获取论文详情
        return similarIds.mapNotNull { result ->
            paperDao.getPaperById(result.paperId)
        }
    }

    suspend fun answerQuestion(question: String, paperIds: List<String>? = null): String {
        val context = buildContext(paperIds)
        val messages = listOf(
            Message("system", "你是一个学术论文助手，基于提供的论文内容回答问题。"),
            Message("user", "上下文：$context\n\n问题：$question")
        )
        return llmProvider.chat(messages)
    }

    private suspend fun buildContext(paperIds: List<String>?): String {
        val papers = paperIds?.let {
            it.mapNotNull { id -> paperDao.getPaperById(id) }
        } ?: paperDao.getAllPapers().first()

        return papers.joinToString("\n\n") { paper ->
            """
            论文标题：${paper.title}
            作者：${paper.authors}
            摘要：${paper.abstract}
            """.trimIndent()
        }
    }
}
```

---

## 📱 页面设计

### 1. 设置页面 (SettingsScreen)
- LLM 后端选择（单选按钮）
- API Key 输入（密码字段）
- 测试连接按钮
- 保存配置

### 2. 论文列表页面 (PapersScreen)
- 显示所有已导入论文
- 搜索栏
- 导入新论文按钮（手动 / arXiv）
- 点击跳转到详情

### 3. arXiv 搜索页面 (ArxivSearchScreen)
- 搜索输入框
- 搜索结果列表
- 论文卡片（标题、作者、摘要）
- 导入按钮

### 4. 论文详情页面 (PaperDetailScreen)
- 论文基本信息
- 摘要和AI生成摘要
- PDF 查看按钮（Chrome Custom Tabs）
- 问答