<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Assumption Autopsy - Practice Mode</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-gray-50 text-gray-800 font-sans min-h-screen flex flex-col">

    <header class="bg-white shadow-sm border-b border-gray-200 py-4 px-6 flex justify-between items-center">
        <h1 class="text-xl font-bold text-blue-700">Assumption Autopsy</h1>
        <span class="text-sm font-medium bg-blue-100 text-blue-800 py-1 px-3 rounded-full">Phylogeny Drill #04</span>
    </header>

    <main class="flex-grow p-6 w-full max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-6">

        <section class="lg:col-span-5 bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden flex flex-col">
            <div class="bg-gray-100 border-b border-gray-200 px-4 py-3 flex justify-between items-center">
                <h2 class="font-semibold text-gray-700">Original Source Exam</h2>
                <span class="text-xs text-gray-500">tbo60-47-final.jpg</span>
            </div>
            <div class="p-4 flex-grow flex items-center justify-center bg-gray-200">
                <img src="placeholder-exam-image.jpg" alt="Biology Olympiad Phylogenetic Tree Question" class="max-w-full h-auto rounded border border-gray-300 shadow-sm">
                </div>
        </section>

        <div class="lg:col-span-7 flex flex-col gap-6">

            <section class="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
                <div class="bg-blue-50 border-b border-blue-100 px-4 py-3">
                    <h2 class="font-semibold text-blue-800">Extracted & Translated Data</h2>
                </div>
                <div class="p-5 text-sm md:text-base leading-relaxed text-gray-700">
                    <p class="font-medium mb-3">Which of the following statements is True/False?</p>
                    <ul class="space-y-2 list-disc pl-5">
                        <li><strong>A.</strong> Organism A is the common ancestor of all organisms.</li>
                        <li><strong>B.</strong> Organism J is more closely related to Organism I than to Organism L.</li>
                        <li><strong>C.</strong> The organisms in the dotted boxes in images 1 and 2 are classified as monophyletic groups.</li>
                        <li><strong>D.</strong> If each letter represents a species, the speciation of I from B is considered cladogenesis.</li>
                    </ul>
                </div>
            </section>

            <section class="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden flex-grow flex flex-col">
                <div class="bg-green-50 border-b border-green-100 px-4 py-3">
                    <h2 class="font-semibold text-green-800">Your Diagnostic Breakdown</h2>
                </div>
                <form class="p-5 flex flex-col flex-grow">
                    <label for="student-logic" class="block text-sm font-medium text-gray-700 mb-2">
                        Evaluate the statements above. Which option is correct, and what is your biological reasoning?
                    </label>
                    <textarea 
                        id="student-logic" 
                        name="student-logic" 
                        rows="6" 
                        class="w-full border border-gray-300 rounded-lg p-3 focus:ring-2 focus:ring-green-500 focus:border-green-500 transition-colors resize-none flex-grow"
                        placeholder="E.g., I believe statement C is false because the box in image 2 represents a paraphyletic group..."></textarea>
                    
                    <div class="mt-4 flex justify-end">
                        <button type="button" class="bg-green-600 hover:bg-green-700 text-white font-medium py-2 px-6 rounded-lg shadow transition-colors">
                            Submit for Autopsy
                        </button>
                    </div>
                </form>
            </section>

        </div>
    </main>
</body>
</html>